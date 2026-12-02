#pragma once

#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>

namespace openpoker::role_ticket_stream {

using Word = std::uint64_t;
using Words = std::array<Word, 8>;
using Block = std::array<Word, 16>;
using Seed = std::array<std::uint8_t, 32>;

inline constexpr std::size_t attempts = 64;
inline constexpr std::size_t encounters = 204;
inline constexpr Word grid = Word{1} << 52;
inline constexpr Word board_count = 34'246'080;
inline constexpr std::array<Word, 2> normalizers{1'624'350, 25'908'876};
struct Proof9Domain {};
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
// Explicit separate address domain; never accepted by the legacy numeric
// full52 profile constructor.
struct Proof11Domain {};
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
struct Proof11ExpandedDomain {};
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
struct Full52ExpandedDomain {};
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
struct Full52UniformDomain {};
#endif
#endif
inline constexpr Word proof11_expanded_normalizer = 82;
#endif
inline constexpr Word proof11_runouts=35*4*3;
#endif
struct WorldDraw {
    std::array<Word, 2> selectors{};
    std::array<std::size_t, 2> blocks{};
};

namespace detail {
// BLAKE2b word constants and round schedule, RFC 7693 sections 2.6 and 2.7.
// This component implements only the fixed keyed/personalized 16-byte ticket address.
inline constexpr Words iv{
    0x6a09e667f3bcc908ULL, 0xbb67ae8584caa73bULL, 0x3c6ef372fe94f82bULL, 0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL, 0x9b05688c2b3e6c1fULL, 0x1f83d9abfb41bd6bULL, 0x5be0cd19137e2179ULL,
};
inline constexpr unsigned schedule[10][16]{
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},
    {14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},
    {7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},
    {2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},
    {13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},
    {10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0},
};

inline void mix(Word& a, Word& b, Word& c, Word& d, Word x, Word y) noexcept {
    a += b + x;
    d = std::rotr(d ^ a, 32);
    c += d;
    b = std::rotr(b ^ c, 24);
    a += b + y;
    d = std::rotr(d ^ a, 16);
    c += d;
    b = std::rotr(b ^ c, 63);
}

inline void compress(Words& state, const Block& block, Word bytes, bool final) noexcept {
    Block v{};
    for (std::size_t i = 0; i < state.size(); ++i) {
        v[i] = state[i];
        v[i+8] = iv[i];
    }
    v[12] ^= bytes;
    if (final) v[14] = ~v[14];
    for (std::size_t round = 0; round < 12; ++round) {
        const auto& s = schedule[round%10];
        for (std::size_t lane = 0; lane < 4; ++lane) {
            mix(v[lane], v[lane+4], v[lane+8], v[lane+12], block[s[2*lane]], block[s[2*lane+1]]);
        }
        for (std::size_t lane = 0; lane < 4; ++lane) {
            mix(v[lane], v[4+(lane+1)%4], v[8+(lane+2)%4], v[12+(lane+3)%4],
                block[s[8+2*lane]], block[s[9+2*lane]]);
        }
    }
    for (std::size_t i = 0; i < state.size(); ++i) state[i] ^= v[i] ^ v[i+8];
}

inline Words keyed_state(const Seed& seed) noexcept {
    Words state = iv;
    state[0] ^= 0x01012040; // digest bytes 64, key bytes 32, fanout 1, depth 1.
    constexpr char personal[] = "OPL-role-bits-v1";
    static_assert(sizeof(personal) == 17);
    for (std::size_t i = 0; i < 16; ++i) {
        state[6+i/8] ^= static_cast<Word>(static_cast<std::uint8_t>(personal[i])) << (8*(i%8));
    }
    Block key{};
    for (std::size_t i = 0; i < seed.size(); ++i) key[i/8] |= static_cast<Word>(seed[i]) << (8*(i%8));
    compress(state, key, 128, false);
    return state;
}
} // namespace detail

template<class Source>
Word bounded_ticket(Word bound, Source&& source) {
    if (!bound) throw std::invalid_argument("role ticket zero bound");
    if (bound == 1) return 0;
    const auto width = std::bit_width(bound-1);
    const Word mask = std::numeric_limits<Word>::max() >> (64-width);
    for (std::size_t block = 0; block < attempts/8; ++block) {
        const Words words = source(block);
        for (const Word word : words) {
            const Word candidate = word & mask;
            if (candidate < bound) return candidate;
        }
    }
    throw std::runtime_error("bounded role ticket rejection exhausted");
}

class Stream final {
    const unsigned profile_;
    const Words keyed_;

    static unsigned profile(unsigned value) {
        if (value >= normalizers.size()) throw std::invalid_argument("role ticket profile");
        return value;
    }

    Words block(Word epoch, unsigned purpose, std::size_t index) const noexcept {
        // Packed <BBHQI address, expressed as two little-endian words.
        Block message{};
        message[0] = static_cast<Word>(profile_) | (static_cast<Word>(purpose) << 8) | (epoch << 32);
        message[1] = (epoch >> 32) | (static_cast<Word>(index) << 32);
        Words result = keyed_;
        detail::compress(result, message, 144, true);
        return result;
    }

public:
    Stream(const Seed& seed, unsigned range_profile) : profile_(profile(range_profile)), keyed_(detail::keyed_state(seed)) {}
    // The named proof domain has its own address byte. Keep the legacy
    // numeric full52 profile constructor closed to profiles zero and one.
    Stream(const Seed& seed, Proof9Domain) : profile_(2), keyed_(detail::keyed_state(seed)) {}
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
    Stream(const Seed& seed, Proof11Domain) : profile_(3), keyed_(detail::keyed_state(seed)) {}
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
    Stream(const Seed& seed, Proof11ExpandedDomain) : profile_(4), keyed_(detail::keyed_state(seed)) {}
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
    Stream(const Seed& seed, Full52ExpandedDomain) : profile_(5), keyed_(detail::keyed_state(seed)) {}
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    Stream(const Seed& seed, Full52UniformDomain) : profile_(6), keyed_(detail::keyed_state(seed)) {}
#endif
#endif
#endif
#endif

    [[nodiscard]] WorldDraw world_with_census(Word epoch) const {
        WorldDraw draw;
        Word pairs = 29;
        Word boards = 20;
        if (profile_ < normalizers.size()) {
            pairs = normalizers[profile_];
            boards = board_count;
        }
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
        if (profile_ == 3) boards = proof11_runouts;
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
        if (profile_ == 5) { pairs = proof11_expanded_normalizer; boards = board_count; }
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        if (profile_ == 6) { pairs = normalizers[0]; boards = board_count; }
#endif
#endif
        if (profile_ == 4) {
            pairs = proof11_expanded_normalizer;
            boards = proof11_runouts;
        }
#endif
#endif
        draw.selectors[0] = bounded_ticket(pairs, [&](std::size_t i) {
            ++draw.blocks[0];
            return block(epoch, 0, i);
        });
        draw.selectors[1] = bounded_ticket(boards, [&](std::size_t i) {
            ++draw.blocks[1];
            return block(epoch, 1, i);
        });
        return draw;
    }

    [[nodiscard]] std::array<Word, 2> world(Word epoch) const {
        return world_with_census(epoch).selectors;
    }

    [[nodiscard]] Words action_block(Word epoch, unsigned target, std::size_t index) const {
        if (target >= 2 || index >= (encounters+7)/8) throw std::invalid_argument("role ticket action block");
        Words result = block(epoch, 2+target, index);
        for (Word& value : result) value &= grid-1;
        // Zero the unused tail lanes. The native training owner will still
        // enforce the combined per-world encounter budget.
        if (index == encounters/8 && encounters%8 != 0) {
            for (std::size_t i = encounters%8; i < result.size(); ++i) result[i] = 0;
        }
        return result;
    }
};
} // namespace openpoker::role_ticket_stream
