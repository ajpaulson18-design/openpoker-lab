#pragma once

#include "virtual_role_root_trusted_snapshot.hpp"

namespace openpoker::virtual_role_root_trusted_publish {
namespace snap = virtual_role_root_trusted_snapshot;
namespace pub = virtual_role_addressed_page_publish;
namespace a = virtual_role_addressed_page_log;
namespace p = virtual_role_authenticated_pages;

struct RootPointer {
    using Trust = snap::Trust;
    static constexpr auto current = "current.root.bin", pending = "current.root.next";
    static constexpr auto other_current = pub::GenerationPointer::current;
    static constexpr auto other_pending = pub::GenerationPointer::pending;
    static constexpr auto size = snap::envelope_size;

    static const p::Hash& generation(const Trust& trust) { return trust.generation; }

    static a::Generation admit(p::Bytes raw, const a::Identity& identity, const Trust& trust,
            p::Word epoch, p::Word rows, p::Word pages) {
        p::require(raw.size() == size && trust.identity == identity && trust.epoch == epoch,
            "root-trusted publisher exact envelope scope");
        const auto g = a::parse_frame(raw.first(a::frame_bytes), trust.generation, identity, epoch, rows, pages);
        snap::verify_certificate(raw.subspan(a::frame_bytes), g, trust);
        return g;
    }

    static void require_successor(const Trust& current_trust, const Trust& successor, p::Bytes raw) {
        p::require(successor.authority == current_trust.authority &&
            p::read_hash(raw.subspan(a::frame_bytes), 288) == current_trust.certificate &&
            successor.stage_transition.has_value(),
            "root-trusted publisher exact continuing authority, predecessor and external Stage transition");
    }
};

class Publisher final {
    pub::BasicPublisher<RootPointer> writer_;
public:
    Publisher(const std::filesystem::path& state, const snap::Trust& trust)
        : writer_(state, trust.identity, trust, trust.epoch) {}

    void recover() { writer_.recover(); }

    void publish(p::Bytes candidate, const snap::Trust& trust, p::Bytes pages, p::Bytes rows, unsigned failpoint) {
        writer_.publish(candidate, trust, pages, rows, failpoint);
    }

    [[nodiscard]] const a::Generation& current() const noexcept { return writer_.current(); }
    [[nodiscard]] const pub::Receipt& receipt() const noexcept { return writer_.receipt(); }
};
}
