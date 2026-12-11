#pragma once

#include "role_ticket_stream.hpp"
#include "virtual_opponent_role_walk.hpp"

namespace openpoker::virtual_role_seeded_tickets {
namespace w = virtual_opponent_role_walk;
namespace t = w::t;
namespace stream = role_ticket_stream;

inline constexpr std::uint64_t compression_work = 2048;
inline constexpr std::uint64_t ticket_work = 16;
inline constexpr std::uint64_t setup_work = 1024;
inline constexpr std::uint64_t work_bound(std::size_t epochs) {
    return setup_work+(1+epochs*(16+27))*compression_work+epochs*204*ticket_work;
}
inline constexpr std::uint64_t t2_work = work_bound(2);
// One keyed state, two action windows, one address/working block at a time,
// selector/request metadata and small outcome receipts fit the existing input
// reserve after replacing the four raw ticket vectors.
inline constexpr std::size_t source_words = 128;
static_assert(t2_work == 185728 && source_words + 72 <= w::f::input_cap);

class Tickets final {
    const stream::Stream& stream_;
    const stream::Word absolute_epoch_;
    const std::array<stream::Word,2> selectors_;
    std::array<stream::Words,2> cache_{};
    std::array<std::size_t,2> counts_{};
    std::array<std::size_t,2> blocks_{};
    std::size_t target_ = 0;
public:
    Tickets(const stream::Stream& source, stream::Word epoch,
            std::array<stream::Word,2> selectors) : stream_(source), absolute_epoch_(epoch), selectors_(selectors) {}

    void require_world(const w::r::Certificate& world) const {
        t::require(world.private_ticket()==selectors_[0] && world.board_rank()==selectors_[1],
                   "seeded ticket source differs from active chance world");
    }
    [[nodiscard]] stream::Word take(std::size_t target, std::size_t index) {
        t::require(target<2 && target==target_ && index==counts_[target] &&
                   counts_[0]+counts_[1]<stream::encounters, "seeded ticket order/combined limit");
        const auto lane=index%8;
        if(lane==0) {
            cache_[target]=stream_.action_block(absolute_epoch_,static_cast<unsigned>(target),index/8);
            ++blocks_[target];
        }
        ++counts_[target];
        return cache_[target][lane];
    }
    void finish(std::size_t target, std::size_t count) {
        t::require(target<2 && target==target_ && count==counts_[target] &&
                   blocks_[target]==(count+7)/8, "seeded ticket target receipt");
        ++target_;
    }
    [[nodiscard]] auto blocks() const {
        t::require(target_==2 && blocks_[0]+blocks_[1]<=27, "seeded ticket complete block census");
        return blocks_;
    }
    [[nodiscard]] std::size_t count() const {
        t::require(target_==2, "seeded ticket counts before completion");
        return counts_[0]+counts_[1];
    }
};
} // namespace openpoker::virtual_role_seeded_tickets
