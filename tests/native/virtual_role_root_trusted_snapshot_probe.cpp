#define OPENPOKER_ROLE_FULL52_SUIT_ORBIT
#define OPENPOKER_ROLE_FULL52_UNIFORM
#define OPENPOKER_ROLE_FULL52_SAMPLED
#define OPENPOKER_ROLE_PROOF11_SAMPLED
#define OPENPOKER_ROLE_PROOF11_EXPANDED
#define OPENPOKER_ROLE_COLD_BUDGET32
#define OPENPOKER_ROLE_COLD_STORE_BACKING
#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#define OPENPOKER_ROLE_COLD_DURABLE_TRAINING
#include "../../native/virtual_role_root_trusted_snapshot.hpp"
#include "../../native/virtual_opponent_role_walk.hpp"
#include <iostream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace snapshot = openpoker::virtual_role_root_trusted_snapshot;
namespace p = snapshot::p;
namespace cow = snapshot::a::cow;
namespace walk = openpoker::virtual_opponent_role_walk;
namespace t = walk::t;
namespace f = walk::f;
using p::Word;
using p::require;

int main(int argc, char** argv) try {
    constexpr std::size_t header = 288, shape_bytes = 40;
    require(argc == 3, "root-trusted explicit request and snapshot directory");
    std::array<unsigned char, header + p::query_cap * shape_bytes> request{};
    const auto bytes = p::read_file(std::filesystem::path(argv[1]), request, header);
    const auto count = p::word(request, 24);
    require(p::magic(request, "OPLMRI01") && p::word(request, 8) == 1 && count <= p::query_cap &&
        bytes == header + shape_bytes * count, "root-trusted named bounded request");

    snapshot::Trust trust{};
    trust.epoch = p::word(request, 16);
    std::copy_n(request.begin() + 32, trust.identity.size(), trust.identity.begin());
    trust.generation = p::read_hash(request, 128);
    trust.certificate = p::read_hash(request, 160);
    trust.authority = p::read_hash(request, 192);
    trust.previous_certificate = p::read_hash(request, 224);
    trust.stage_transition = p::read_hash(request, 256);
    const auto game = p::hash({}, "OpenPoker fixed 1105 betting occurrences full52 all ordered uniform holdings v1");
    const auto profile = p::hash({}, "OpenPoker full52 physical domain6 visible suit orbit profile7 Q52 R365 A52 durable v1");
    require(std::equal(game.begin(), game.end(), trust.identity.begin()) &&
        std::equal(profile.begin(), profile.end(), trust.identity.begin() + 32) &&
        p::hex(trust.authority) == "29cd57771fe4f4a476c44b608911942f738ba996516b9ae3911c4b82418bdbf9",
        "root-trusted named full52 semantic authority");

    snapshot::Snapshot reader(snapshot::pub::directory(argv[2]), trust);
    const auto admitted = reader.receipt();
    require(admitted.page_reads == 1 && !admitted.record_reads && !admitted.history_keys,
        "root-trusted exact root-only admission receipt");
    t::betting::Template source(t::configuration(), t::template_limits());
    f::g::Geometry geometry;
    f::g::census(source, source.root(), {}, geometry);
    f::validate_source(source, geometry);
    walk::r::h::Limits limits;
    constexpr Word history_setup_work = 1280 + 4096 * 1105;
    limits.work = history_setup_work + 2048 * count;
    limits.nodes = 1105;
    limits.entries = 32 * 1105 + 1;
    limits.owned_bytes = t::history_bytes;
    limits.depth = 15;
    walk::r::h::History history(source, t::prepared::DeckDefinition::full52(), limits);
    require(history.receipt().work == history_setup_work, "root-trusted exact History setup charge");

    std::vector<unsigned char> proof{'O','P','L','M','R','O','0','1'};
    proof.reserve(8 + 18 * 8 + p::query_cap * (8 + p::leaf_bytes + 289));
    auto word = [&](Word value) {
        std::array<unsigned char, 8> raw{};
        cow::set_word(raw, 0, value);
        proof.insert(proof.end(), raw.begin(), raw.end());
    };
    word(count);
    for (auto value : reader.aggregate()) word(value);
    word(admitted.envelope_bytes);
    word(admitted.page_reads);
    word(admitted.page_bytes);
    for (std::size_t i = 0; i < count; ++i) {
        const auto at = header + i * shape_bytes;
        const p::cold::Shape shape{p::word(request, at), p::word(request, at + 8), p::word(request, at + 16),
            p::word(request, at + 24), p::word(request, at + 32)};
        const auto result = reader.lookup(shape, history);
        word(result.entry ? 1 : 0);
        if (result.entry) {
            proof.insert(proof.end(), result.entry->wire.begin(), result.entry->wire.end());
            proof.insert(proof.end(), result.record.begin(), result.record.begin() + static_cast<std::ptrdiff_t>(result.size));
        }
    }
    const auto& receipt = reader.receipt();
    for (auto value : {receipt.history_keys, receipt.page_reads, receipt.page_bytes, receipt.page_hits,
            receipt.record_reads, receipt.record_bytes, history.receipt().work - history_setup_work}) word(value);
#ifdef _WIN32
    require(_setmode(_fileno(stdout), _O_BINARY) != -1, "root-trusted binary proof mode");
#endif
    std::cout.write(reinterpret_cast<const char*>(proof.data()), static_cast<std::streamsize>(proof.size()));
    require(bool(std::cout), "root-trusted complete proof output");
    return 0;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 2;
}
