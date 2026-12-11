#pragma once

// An isolated, read-only native view of an externally audited role generation.
#include "virtual_role_addressed_page_publish.hpp"
#include "virtual_dyadic_history.hpp"

namespace openpoker::virtual_role_root_trusted_snapshot {
namespace a = virtual_role_addressed_page_log;
namespace p = virtual_role_authenticated_pages;
namespace pub = virtual_role_addressed_page_publish;
namespace cold = virtual_role_cold_rows;
using p::Bytes;
using p::Hash;
using p::Word;
using p::require;

inline constexpr std::size_t certificate_size = 352;
inline constexpr std::size_t envelope_size = a::frame_bytes + certificate_size;
inline constexpr Word live_slot_cap = 4200;
inline constexpr std::string_view certificate_domain = "OPL-ROOT-TRUST-ADMISSION-CERTIFICATE-V1";

struct Trust {
    a::Identity identity{};
    Word epoch = 0;
    Hash generation{}, certificate{}, authority{};
    std::optional<Hash> previous_certificate, stage_transition;
};

inline void verify_certificate(Bytes raw, const a::Generation& g, const Trust& trust) {
    require(raw.size() == certificate_size && p::magic(raw, "OPLMRC01") &&
        p::word(raw, 8) == 1 && p::hash(raw, certificate_domain) == trust.certificate,
        "root-trusted exact externally authenticated certificate");
    const auto initial = p::word(raw, 24);
    const auto changed = p::word(raw, 32);
    const auto new_live = p::word(raw, 40);
    const auto previous = p::read_hash(raw, 288);
    const auto transition = p::read_hash(raw, 320);
    const bool complete_audit = initial == 1 && g.epoch == 32 && changed == 0 &&
        new_live == 0 && previous == p::zero_hash;
    const bool successor = initial == 0 && g.epoch > 32 && changed > 0 &&
        changed <= pub::new_rows_cap && new_live <= changed && previous != p::zero_hash;
    require((complete_audit || successor) && transition != p::zero_hash && g.rows != 0 && g.pages != 0,
        "root-trusted exact certificate issuer transition shape");
    require(p::word(raw, 16) == g.epoch && p::word(raw, 48) == g.pages && p::word(raw, 56) == g.rows &&
        std::equal(g.identity.begin(), g.identity.end(), raw.begin() + 128) &&
        trust.authority != p::zero_hash && p::read_hash(raw, 224) == trust.authority &&
        p::read_hash(raw, 256) == trust.generation,
        "root-trusted exact semantic authority and generation binding");
    const auto& aggregate = g.root.base.aggregate;
    for (std::size_t i = 0; i < aggregate.size(); ++i) {
        require(aggregate[i] == p::word(raw, 64 + 8 * i), "root-trusted exact certificate root census binding");
    }
    require(aggregate[2] <= live_slot_cap, "root-trusted exact live slot cap");
    require((!trust.previous_certificate || *trust.previous_certificate == previous) &&
        (!trust.stage_transition || *trust.stage_transition == transition),
        "root-trusted exact authorized predecessor and stage transition binding");
}

struct Receipt {
    Word envelope_bytes = 0, page_reads = 0, page_bytes = 0, page_hits = 0;
    Word history_keys = 0, record_reads = 0, record_bytes = 0;
};

class Snapshot final {
    struct Slot {
        a::Page page{};
        Word last_use = 0;
    };

    pub::File pages_, rows_;
    a::Generation generation_{};
    std::array<Slot, p::cache_pages> cache_{};
    Word clock_ = 0;
    Receipt receipt_{};

    const a::Page& open(const a::Ref& ref) {
        ref.within(generation_.pages);
        ++clock_;
        for (auto& slot : cache_) {
            if (slot.last_use && slot.page.ref.where == ref.where) {
                require(slot.page.ref == ref, "root-trusted exact cached physical page identity");
                ++receipt_.page_hits;
                slot.last_use = clock_;
                return slot.page;
            }
        }
        auto& slot = *std::min_element(cache_.begin(), cache_.end(), [](const Slot& a, const Slot& b) {
            return a.last_use < b.last_use;
        });
        slot.last_use = 0;
        slot.page.size = static_cast<std::size_t>(ref.size());
        pages_.read(ref.offset(), std::span(slot.page.raw).first(slot.page.size));
        a::validate_page(slot.page, ref, generation_.rows);
        ++receipt_.page_reads;
        receipt_.page_bytes += slot.page.size;
        slot.last_use = clock_;
        return slot.page;
    }

public:
    // The exact frame and certificate are read together from one opened file.
    // Only preauthenticated digests grant admission. No trust is derived from this file.
    Snapshot(const std::filesystem::path& state, const Trust& trust)
        : pages_(state / "pages.bin", pub::File::Mode::read), rows_(state / "rows.bin", pub::File::Mode::read) {
        pub::File envelope(state / "current.root.bin", pub::File::Mode::read);
        require(envelope.size() == envelope_size, "root-trusted exact atomic envelope extent");
        std::array<unsigned char, envelope_size> raw{};
        envelope.read(0, raw);
        receipt_.envelope_bytes = raw.size();
        generation_ = a::parse_frame(Bytes(raw).first(a::frame_bytes), trust.generation, trust.identity, trust.epoch,
            rows_.size(), pages_.size());
        verify_certificate(Bytes(raw).subspan(a::frame_bytes), generation_, trust);
        open(generation_.root);
    }

    [[nodiscard]] const p::Aggregate& aggregate() const noexcept { return generation_.root.base.aggregate; }
    [[nodiscard]] const Receipt& receipt() const noexcept { return receipt_; }

    // The History must belong to the enclosing named game owner whose authority
    // was authenticated at admission. Never call this with a fabricated Stage shape.
    a::Result lookup(const cold::Shape& shape, virtual_dyadic_history::History& history) {
        require(receipt_.history_keys < p::query_cap, "root-trusted bounded Stage key inventory");
        const Word key = p::key(shape);
        const auto cursor = history.replay_decision_cursor(shape.ordinal);
        const auto info = history.decision_key(cursor);
        require(info.ordinal == shape.ordinal && info.actor == shape.actor && info.source == shape.source &&
            info.actions == shape.actions, "root-trusted exact whole-game History source/action identity");
        ++receipt_.history_keys;
        a::Ref ref = generation_.root;
        for (std::size_t depth = 0; depth != 4; ++depth) {
            const auto& page = open(ref);
            if (page.leaf) {
                // open has already validated every key and the strict order.
                const auto bytes = page.bytes();
                auto key_at = [&](std::size_t index) {
                    const auto at = p::header + index * p::leaf_bytes;
                    return (p::word(bytes, at) << 55) | (p::word(bytes, at + 8) << 44) | p::word(bytes, at + 16);
                };
                std::size_t first = 0, last = page.count;
                while (first < last) {
                    const auto mid = first + (last - first) / 2;
                    if (key_at(mid) < key) first = mid + 1;
                    else last = mid;
                }
                if (first == page.count || key_at(first) != key) return {};
                const auto entry = p::read_entry(bytes, p::header + first * p::leaf_bytes);
                require(entry.shape == shape, "root-trusted accessed descriptor exact Stage shape");
                a::Result result{};
                result.entry = entry;
                if (entry.present) {
                    result.size = static_cast<std::size_t>(entry.size);
                    auto record = std::span(result.record).first(result.size);
                    rows_.read(entry.offset, record);
                    a::cow::validate_appended_record(entry, record, generation_.epoch, entry.offset);
                    ++receipt_.record_reads;
                    receipt_.record_bytes += entry.size;
                }
                return result;
            }
            const auto bytes = page.bytes();
            std::size_t first = 0, last = page.count;
            while (first < last) {
                const auto mid = first + (last - first) / 2;
                if (p::word(bytes, p::header + mid * a::ref_bytes + 40) < key) first = mid + 1;
                else last = mid;
            }
            if (first == page.count) return {};
            ref = a::read_ref(bytes, p::header + first * a::ref_bytes);
            if (key < ref.base.lo) return {};
        }
        throw std::runtime_error("root-trusted bounded page lookup depth");
    }
};
}  // namespace openpoker::virtual_role_root_trusted_snapshot
