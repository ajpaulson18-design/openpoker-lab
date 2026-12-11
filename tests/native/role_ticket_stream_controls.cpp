#include "../../native/role_ticket_stream.hpp"

#include <iostream>
#include <stdexcept>

namespace tickets = openpoker::role_ticket_stream;

int main() {
    try {
        for (const unsigned seed_kind : {0U, 1U, 2U}) {
            tickets::Seed seed{};
            for (std::size_t i = 0; i < seed.size(); ++i) {
                if (seed_kind == 1) seed[i] = static_cast<std::uint8_t>(i);
                if (seed_kind == 2) seed[i] = 255;
            }
            for (const unsigned profile : {0U, 1U}) {
                const tickets::Stream stream(seed, profile);
                for (const tickets::Word epoch : {tickets::Word{0}, tickets::Word{256}, tickets::Word{1} << 32,
                                                  std::numeric_limits<tickets::Word>::max()}) {
                    const auto world = stream.world(epoch);
                    std::cout << "WORLD " << seed_kind << ' ' << profile << ' ' << epoch << ' ' << world[0] << ' ' << world[1] << '\n';
                    for (const unsigned target : {0U, 1U}) {
                        for (const std::size_t block : {0U, 1U, 25U}) {
                            std::cout << "ACTION " << seed_kind << ' ' << profile << ' ' << epoch << ' ' << target << ' ' << block;
                            for (const auto ticket : stream.action_block(epoch, target, block)) std::cout << ' ' << ticket;
                            std::cout << '\n';
                        }
                    }
                }
            }
        }
        std::size_t requests = 0;
        const auto last = tickets::bounded_ticket(5, [&](std::size_t i) {
            ++requests;
            tickets::Words words{};
            words.fill(7);
            if (i == 7) words.back() = 4;
            return words;
        });
        if (last != 4 || requests != 8) throw std::runtime_error("last-attempt control");
        try {
            tickets::bounded_ticket(5, [](std::size_t) {
                tickets::Words words{};
                words.fill(7);
                return words;
            });
            throw std::logic_error("unrefused exhaustion");
        } catch (const std::runtime_error&) {
            std::cout << "EXHAUSTED\n";
        }
        try {
            (void)tickets::Stream(tickets::Seed{}, 0).action_block(0, 1, 26);
            throw std::logic_error("unrefused action block");
        } catch (const std::invalid_argument&) {
            std::cout << "ACTION_RANGE_REFUSED\n";
        }
        std::cout << "PASS 24 144 8\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
