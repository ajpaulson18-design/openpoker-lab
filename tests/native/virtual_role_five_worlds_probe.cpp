#define OPENPOKER_ROLE_CONTINUOUS_ENTRY openpoker_preserved_continuous_main
#include "virtual_role_checkpoint_continuous_probe.cpp"

namespace {
template<class Control>
void with_control_store(std::size_t rows,Control&& control) {
    r::e::Limits limits;
    limits.max_epochs=r::e::role_five_epochs;limits.omit_zero_families=true;limits.omit_uniform_policies=true;
    limits.max_stage_rows=rows;limits.max_stage_slots=4*rows;
    limits.max_rows_touched=limits.max_epochs*rows;limits.max_slots_touched=4*limits.max_rows_touched;
    limits.policy_reads_per_row=1;limits.max_reads=limits.max_rows_touched;
    limits.catalog_max_public_blocks=1;limits.catalog_max_holding_count=rows;
    const auto storage=r::e::forecast(limits);
    r::c::Limits c{1,rows,4*rows,1,rows,3*limits.max_reads,0,0,0};
    c.max_work=r::c::Catalog::work_forecast(c);
    c.max_metadata_entries=r::c::Catalog::metadata_word_forecast(c);
    c.max_metadata_payload_bits=64*c.max_metadata_entries;
    t::require(2*(t::template_cap+t::history_cap+storage.component_work+c.max_work)<=t::work_cap &&
        storage.entries+c.max_metadata_entries+166433<=t::entries_cap &&
        storage.payload_bits+c.max_metadata_payload_bits+131072*64ULL+8*t::history_bytes<=t::payload_cap,
        "five-world typed control preflight");
    t::betting::Template source(t::configuration(),t::template_limits());
    r::h::Limits h;
    h.work=t::history_cap;h.nodes=1105;h.entries=35361;h.owned_bytes=t::history_bytes;h.depth=15;
    r::h::History history(source,p::DeckDefinition::reduced(t::deck_cards),h);
    r::c::Catalog catalog(history,{rows,rows},c);
    r::e::Store store(catalog,history,{rows,rows},limits,r::e::ArithmeticContract::weighted_joint_role_continuous);
    control(store,history);
}

void allocation_refusal(r::e::Store& store,r::h::History& history) {
    auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
    std::array<r::c::RowId,50> ids{};
    for (std::size_t i=0;i<ids.size();++i) ids[i]=lease.frozen_policy(history.root(),0,i).id;
    lease.seal_raw_walk(50,200,50);
    const auto d=store.regret_denominator_value(),q=store.average_denominator_value();
    const std::array<Integer,4> raw{d,-d,0,0},zero{};
    std::size_t accepted=0;
    try {
        for (auto id:ids) {lease.stage(id,raw,zero,q,d);++accepted;}
    } catch (const r::e::Error& error) {
        const auto& receipt=store.receipt();
        t::require(error.kind()==r::e::ErrorKind::resource_limit &&
            std::string_view(error.what())=="sparse typed row allocation exceeds preadmission" &&
            accepted==49 && receipt.commits==0 && receipt.current_rows==0 && receipt.pending_rows==49 &&
            receipt.requested_peak_cells.regrets==196 && receipt.requested_peak_cells.averages==0 &&
            receipt.requested_peak_cells.policies==196 && store.failed(),"five-world typed guard before allocation and publication");
        return;
    }
    throw std::runtime_error("five-world typed allocation guard accepted a 200-cell regret request");
}

void semantic_visits(r::e::Store& store,r::h::History& history) {
    const auto d=store.regret_denominator_value(),q=store.average_denominator_value();
    const Integer u=q/4;
    const std::array<Integer,4> averages{u,u,u,u},zero{};
    for (std::size_t epoch=0;epoch<r::e::role_five_epochs;++epoch) {
        {
            auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
            std::array<r::c::RowId,136> ids{};
            for (std::size_t i=0;i<ids.size();++i) ids[i]=lease.frozen_policy(history.root(),0,i).id;
            lease.seal_raw_walk(136,544,136);
            for (std::size_t i=0;i<ids.size();++i) lease.stage(ids[i],zero,i?zero:averages,q,d);
        }
        store.commit();
    }
    std::size_t count=0;
    store.visit_committed([&](auto,std::span<const Integer> rr,std::span<const Integer> aa,std::span<const std::uint64_t> policy) {
        ++count;
        t::require(rr.size()==4 && aa.size()==4 && policy.size()==4 &&
            std::all_of(rr.begin(),rr.end(),[](const Integer& x){return x==0;}) &&
            std::all_of(aa.begin(),aa.end(),[&](const Integer& x){return x==5*u;}) &&
            std::all_of(policy.begin(),policy.end(),[](std::uint64_t x){return x==t::grid/4;}),
            "five-world semantic control exact exported policy and average");
    });
    const auto& saved=store.receipt();
    t::require(count==1 && saved.commits==5 && saved.staged_rows==680 && saved.staged_slots==2720 &&
        saved.current_slots==4 && saved.committed_cells.regrets==0 && saved.committed_cells.averages==4 &&
        saved.committed_cells.policies==0 && saved.requested_peak_cells.regrets==0 &&
        saved.requested_peak_cells.averages==8 && saved.requested_peak_cells.policies==0 && !store.failed(),
        "five-world semantic visits exceed legacy visit ceiling within typed allocation");
}

void controls() {
    with_control_store(50,allocation_refusal);
    with_control_store(136,semantic_visits);
    std::cout<<"TYPED_PREALLOCATION_PASS 49 196 200\nSEMANTIC_VISITS_PASS 680 2720 4 8\n";
}
} // namespace

int main(int argc,char** argv) {
    try {
        constexpr auto count=r::e::role_five_epochs;
#ifdef OPENPOKER_ROLE_PROOF9_QUALITY
        constexpr bool proof=true;
#else
        constexpr bool proof=false;
#endif
        t::require(argc==2,"one explicit five-world role request required");
        if (std::string_view(argv[1])=="--typed-controls") {
            t::require(!proof,"five-world allocation controls require the original target");
            controls();return 0;
        }
        const auto model=resume::admit(r::PersistentCarrier::compact_continuous,true,true,count,proof);
        Input input{std::filesystem::path(argv[1])};
        input.magic(proof?"OPLR9I01":"OPLR5I01");
        const auto version=input.word(),profile=input.word(),requested=input.word(),first=input.word();
        t::require(version==1 && (proof?profile==2:profile<2) && requested==count &&
            (proof?first==0:first<=std::numeric_limits<std::uint64_t>::max()-count),
            "five-world role lifetime, profile or absolute start");
        std::array<std::uint64_t,4> seed{};
        for (auto& word:seed) word=input.word();
        input.end();
        if (proof) {
            std::array<std::uint64_t,4> ascending{};
            for (std::size_t i=0;i<32;++i) ascending[i/8]|=static_cast<std::uint64_t>(i)<<(8*(i%8));
            t::require(seed==std::array<std::uint64_t,4>{} || seed==ascending ||
                std::all_of(seed.begin(),seed.end(),[](std::uint64_t value){
                    return value==std::numeric_limits<std::uint64_t>::max();
                }),"proof9 role quality seed outside fixed study");
        }
        SeededSchedule<count> schedule(profile,first,seed);
        with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
            Output out(model.output);
            out.magic(proof?"OPLR9E01":"OPLR5E01");
            write_model(out,model,profile,first,f::input_cap);
            words(out,seed);
            std::uint64_t parent=1'044'096;
            write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);
            final_checkpoint(out,owner,catalog,history,chance,parent,count);
            out.magic("OPLR5S01");
            for (auto cells:{r::e::role_five_committed,r::e::role_five_resident,owner.storage_receipt().committed_cells,
                owner.storage_receipt().requested_peak_cells}) {
                words(out,std::array<std::uint64_t,3>{cells.regrets,cells.averages,cells.policies});
            }
            parent+=resume::typed_receipt_work+schedule.receipt(out);
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,proof?"OPLR9F01":"OPLR5F01");
        });
        return 0;
    } catch (const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 2;
    }
}
