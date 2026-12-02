#include "../../native/exact_selected_kernel.hpp"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace {
using openpoker::exact_selected_kernel::detail::Rank;
using openpoker::exact_selected_kernel::detail::rank_seven;
constexpr std::string_view kProtocol = "OPENPOKER_FULL52_LITERAL_RANK_CENSUS_V1";
constexpr std::size_t kMaxLineBytes = 256;
constexpr std::uint64_t kMaxBoardSets = 1'712'304;

std::uint64_t number(const std::string& token, std::uint64_t maximum, const char* label) {
    if (token.empty() || token.size() > 10) throw std::runtime_error(label);
    std::uint64_t value = 0;
    for (const char c : token) {
        if (c < '0' || c > '9') throw std::runtime_error(label);
        const auto digit = static_cast<std::uint64_t>(c - '0');
        if (value > maximum / 10 || (value == maximum / 10 && digit > maximum % 10))
            throw std::runtime_error(label);
        value = value * 10 + digit;
        if (value > maximum) throw std::runtime_error(label);
    }
    return value;
}

std::uint64_t choose(std::uint64_t n, std::uint64_t k) {
    if (k > n) return 0;
    k = std::min(k, n - k);
    std::uint64_t value = 1;
    for (std::uint64_t i = 1; i <= k; ++i) value = value * (n - k + i) / i;
    return value;
}

struct Query {
    std::array<std::uint8_t, 4> private_cards{};
    std::array<std::uint8_t, 5> prefix{};
    std::size_t prefix_size = 0;
};

Query parse(const std::string& line) {
    if (line.size() > kMaxLineBytes) throw std::runtime_error("request line exceeds 256 bytes");
    std::istringstream input(line);
    std::string token;
    if (!(input >> token) || token != kProtocol) throw std::runtime_error("protocol identifier");
    Query query;
    for (auto& card : query.private_cards) {
        if (!(input >> token)) throw std::runtime_error("incomplete physical pair");
        card = static_cast<std::uint8_t>(number(token, 51, "private card id"));
    }
    if (!(input >> token)) throw std::runtime_error("missing prefix length");
    query.prefix_size = static_cast<std::size_t>(number(token, 5, "prefix length"));
    if (query.prefix_size != 0 && query.prefix_size != 3 &&
        query.prefix_size != 4 && query.prefix_size != 5)
        throw std::runtime_error("prefix length must be 0, 3, 4, or 5");
    for (std::size_t i = 0; i < query.prefix_size; ++i) {
        if (!(input >> token)) throw std::runtime_error("incomplete visible prefix");
        query.prefix[i] = static_cast<std::uint8_t>(number(token, 51, "prefix card id"));
    }
    if (input >> token) throw std::runtime_error("extra request token");

    std::array<bool, 52> seen{};
    for (const auto card : query.private_cards) {
        if (seen[card]) throw std::runtime_error("private hands overlap or repeat");
        seen[card] = true;
    }
    for (std::size_t i = 0; i < query.prefix_size; ++i) {
        const auto card = query.prefix[i];
        if (seen[card]) throw std::runtime_error("prefix is blocked or repeats a card");
        seen[card] = true;
    }
    if (!(query.private_cards[0] < query.private_cards[1] && query.private_cards[2] < query.private_cards[3]))
        throw std::runtime_error("private hands must be in canonical ascending order");
    if (query.prefix_size >= 3 &&
        !(query.prefix[0] < query.prefix[1] && query.prefix[1] < query.prefix[2]))
        throw std::runtime_error("flop prefix must be in canonical ascending order");
    return query;
}

struct Census {
    std::uint64_t board_sets = 0;
    std::uint64_t wins = 0;
    std::uint64_t ties = 0;
    std::uint64_t losses = 0;
    std::uint64_t rank_calls = 0;
};

void visit_sets(const Query& query,const std::vector<std::uint8_t>& available,
                std::array<std::uint8_t,5>& board,std::size_t need,Census& result,
                std::size_t start,std::size_t remaining) {
    if (remaining == 0) {
        std::array<std::uint8_t, 7> sb{query.private_cards[0], query.private_cards[1],
            board[0], board[1], board[2], board[3], board[4]};
        std::array<std::uint8_t, 7> bb{query.private_cards[2], query.private_cards[3],
            board[0], board[1], board[2], board[3], board[4]};
        const Rank first = rank_seven(sb);
        const Rank second = rank_seven(bb);
        result.rank_calls += 2;
        ++result.board_sets;
        if (second < first) ++result.wins;
        else if (first < second) ++result.losses;
        else ++result.ties;
        return;
    }
    for (std::size_t i = start; i + remaining <= available.size(); ++i) {
        board[query.prefix_size + (need - remaining)] = available[i];
        visit_sets(query,available,board,need,result,i+1,remaining-1);
    }
}

Census evaluate(const Query& query) {
    std::array<bool, 52> blocked{};
    for (const auto card : query.private_cards) blocked[card] = true;
    for (std::size_t i = 0; i < query.prefix_size; ++i) blocked[query.prefix[i]] = true;
    std::vector<std::uint8_t> available;
    available.reserve(48 - query.prefix_size);
    for (std::uint8_t card = 0; card < 52; ++card)
        if (!blocked[card]) available.push_back(card);
    const auto need = 5 - query.prefix_size;
    const auto bound = choose(available.size(), need);
    if (bound == 0 || bound > kMaxBoardSets) throw std::runtime_error("board-set work bound");

    Census result;
    std::array<std::uint8_t, 5> board = query.prefix;
    visit_sets(query,available,board,need,result,0,need);
    if (result.board_sets != bound || result.rank_calls != 2 * result.board_sets ||
        result.wins + result.ties + result.losses != result.board_sets)
        throw std::runtime_error("literal census conservation");
    return result;
}

} // namespace

int main() {
    try {
#ifdef _WIN32
        if (_setmode(_fileno(stdin),_O_BINARY)==-1 || _setmode(_fileno(stdout),_O_BINARY)==-1 ||
            _setmode(_fileno(stderr),_O_BINARY)==-1)
            throw std::runtime_error("binary native streams unavailable");
#endif
        std::string line;
        line.reserve(kMaxLineBytes);
        for (;;) {
            const auto next=std::cin.get();
            if (next==std::char_traits<char>::eof()) throw std::runtime_error("missing request newline");
            if (next=='\n') break;
            if (line.size()==kMaxLineBytes) throw std::runtime_error("request line exceeds 256 bytes");
            line.push_back(static_cast<char>(next));
        }
        if (std::cin.get()!=std::char_traits<char>::eof()) throw std::runtime_error("one query per process");
        const Query query = parse(line);
        const Census result = evaluate(query);
        std::cout << "{\"protocol\":\"" << kProtocol
                  << "\",\"status\":\"ok\",\"pair\":[["
                  << static_cast<unsigned>(query.private_cards[0]) << ','
                  << static_cast<unsigned>(query.private_cards[1]) << "],["
                  << static_cast<unsigned>(query.private_cards[2]) << ','
                  << static_cast<unsigned>(query.private_cards[3]) << "]],\"prefix\":[";
        for (std::size_t i = 0; i < query.prefix_size; ++i) {
            if (i) std::cout << ',';
            std::cout << static_cast<unsigned>(query.prefix[i]);
        }
        std::cout << "],\"board_sets\":" << result.board_sets
                  << ",\"wins\":" << result.wins
                  << ",\"ties\":" << result.ties
                  << ",\"losses\":" << result.losses
                  << ",\"rank_calls\":" << result.rank_calls << "}\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "FULL52_LITERAL_RANK_CENSUS_REFUSAL " << error.what() << '\n';
        return 2;
    }
}
