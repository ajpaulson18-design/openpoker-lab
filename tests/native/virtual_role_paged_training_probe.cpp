// Execute the original exact seeded sampled walk against a certified paged predecessor.
#define OPENPOKER_ROLE_FULL52_SUIT_ORBIT
#define OPENPOKER_ROLE_FULL52_UNIFORM
#define OPENPOKER_ROLE_FULL52_SAMPLED
#define OPENPOKER_ROLE_PROOF11_SAMPLED
#define OPENPOKER_ROLE_PROOF11_EXPANDED
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_BUDGET32
#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#define OPENPOKER_ROLE_COLD_DURABLE_TRAINING
#define OPENPOKER_ROLE_COLD_STORE_BACKING
#define OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION
#define OPENPOKER_ROLE_PAGED_COLD_TRAINING
#define OPENPOKER_ROLE_RESUME_ENTRY openpoker_preserved_paged_resume_main
#include "virtual_role_checkpoint_resume_probe.cpp"

namespace {
namespace paged = openpoker::virtual_role_paged_epoch_backing;
namespace a = openpoker::virtual_role_addressed_page_log;
namespace page = openpoker::virtual_role_authenticated_pages;
namespace snap = openpoker::virtual_role_root_trusted_snapshot;
namespace cow = openpoker::virtual_role_authenticated_page_cow;

page::Hash hash_argument(std::string_view hex) {
    const auto words=expected_digest(hex);
    page::Hash raw{};
    for (std::size_t i=0;i<words.size();++i) cow::set_word(raw,8*i,words[i]);
    return raw;
}

a::Identity named_game_identity(const std::array<std::uint64_t,4>& seed) {
    a::Identity raw{};
    const auto game=page::hash({}, "OpenPoker fixed 1105 betting occurrences full52 all ordered uniform holdings v1");
    const auto profile=page::hash({}, "OpenPoker full52 physical domain6 visible suit orbit profile7 Q52 R365 A52 durable v1");
    cow::set_bytes(raw,0,game);
    cow::set_bytes(raw,32,profile);
    cow::set_bytes(raw,64,SeededSchedule<32>::seed_bytes(seed));
    return raw;
}

void train(const std::filesystem::path& prior,const std::filesystem::path& staging,
        const std::array<std::uint64_t,4>& seed,const snap::Trust& trust) {
    const auto admission=paged::Owner::authenticate(prior,trust);
    const auto& generation=admission.generation();
    const auto& census=generation.root.base.aggregate;
    r::e::DurableBatchLimits plan{};
    plan.enabled=true;
    plan.absolute_start=32;
    plan.persistent_rows=r::e::role_budget_rows;
    plan.persistent_slots=r::e::role_budget_slots;
    plan.prior_indexed=census[0];
    plan.prior_live=census[1];
    plan.prior_slots=census[2];
    plan.prior_extent=generation.rows;
    constexpr std::size_t count=16;
    const auto model=resume::admit_durable_batch(count,plan,resume::Budget32{400,1100,450,180});
    auto backing=std::make_unique<paged::Owner>(prior,staging,admission);
    const auto& initial=backing->physical_receipt();
    t::require(initial.page_reads==1 && !initial.record_reads && !initial.lookup_queries &&
        initial.frame_read_calls==1 && generation.root.size()==initial.page_bytes,
        "paged role training root-only initial storage read");
    with_checkpoint_owners(model,7,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
        Output out(model.output,staging/"trace.spool");
        out.magic("OPLRPT01");
        SeededSchedule<count> schedule(7,32,seed);
        std::uint64_t parent=1044096+512+128*2652;
        write_seeded_worlds(out,source,history,owner,model,schedule,parent,33);
        const auto& storage=owner.storage_receipt();
        const auto& backing=owner.paged_backing();
        const auto& physical=backing.physical_receipt();
        t::require(owner.receipt().commits==count && backing.generation().epoch==48 && physical.epochs==count &&
            storage.staged_rows==physical.changes && physical.changes==physical.lookup_queries &&
            !storage.export_calls && storage.staged_rows<=400 &&
            storage.staged_slots<=1100 && storage.quantized_rows<=180,
            "paged role training complete exact bounded continuation");
        out.magic("OPLRPS01");
        words(out,backing.generation().root.base.aggregate);
        words(out,physical.values());
        words(out,std::array<std::uint64_t,5>{sizeof(paged::Owner),backing.history_work(),storage.staged_rows,
            storage.staged_slots,storage.quantized_rows});
        parent+=schedule.receipt(out);
        publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLRPF01");
    },std::move(backing));
}
}

int main(int argc,char** argv) try {
    t::require(argc==6,"paged role training requires prior, isolated staging, seed and two external trust hashes");
    const auto seed=expected_digest(argv[3]);
    const snap::Trust trust{named_game_identity(seed),32,hash_argument(argv[4]),hash_argument(argv[5]),
        hash_argument("29cd57771fe4f4a476c44b608911942f738ba996516b9ae3911c4b82418bdbf9"),std::nullopt,std::nullopt};
    train(argv[1],argv[2],seed,trust);
    return 0;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 2;
}
