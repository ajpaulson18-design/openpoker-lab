#define OPENPOKER_ROLE_CONTINUOUS_ENTRY openpoker_preserved_continuous_main
#include "virtual_role_checkpoint_continuous_probe.cpp"
#include <chrono>
#include <optional>

namespace {
template<class Control>
void with_control_store(std::size_t rows,Control&& control,bool scheduled=false,bool leased=false,bool direct=false) {
    r::e::Limits limits;
    limits.max_epochs=r::e::role_five_epochs;limits.omit_zero_families=true;limits.omit_uniform_policies=true;
    limits.max_stage_rows=rows;limits.max_stage_slots=4*rows;
    limits.max_rows_touched=limits.max_epochs*rows;limits.max_slots_touched=4*limits.max_rows_touched;
    limits.policy_reads_per_row=1;limits.max_reads=limits.max_rows_touched;
    limits.catalog_max_public_blocks=1;limits.catalog_max_holding_count=rows;
    if (scheduled) {
        limits.scheduled_quantized_rows_per_epoch=1;
        limits.final_only_export=true;
    }
    if (leased) {limits.resolve_view_leased=true;limits.catalog_max_menu_actions=4;}
    limits.direct_role_stage=direct;
    const auto storage=r::e::forecast(limits);
    r::c::Limits c{1,rows,4*rows,1,rows,3*limits.max_reads,0,0,0};
    if (leased) {c.max_menu_actions=4;c.combined_views=true;}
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
    if constexpr (std::is_invocable_v<Control,r::e::Store&,r::h::History&,r::c::Catalog&>)
        control(store,history,catalog);
    else control(store,history);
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

void scheduled_quantizer_guard(r::e::Store& store,r::h::History& history) {
    auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
    const auto first=lease.frozen_policy(history.root(),0,0).id;
    const auto second=lease.frozen_policy(history.root(),0,1).id;
    lease.seal_raw_walk(2,8,2);
    const auto d=store.regret_denominator_value(),q=store.average_denominator_value();
    const std::array<Integer,4> raw{d,-d,0,0},zero{};
    lease.stage(first,raw,zero,q,d);
    try {lease.stage(second,raw,zero,q,d);}
    catch (const r::e::Error& error) {
        const auto& receipt=store.receipt();
        t::require(error.kind()==r::e::ErrorKind::resource_limit &&
            std::string_view(error.what())=="sparse scheduled quantized row bound exceeded" &&
            receipt.quantized_rows==1 && receipt.current_rows==0 && receipt.pending_rows==1 &&
            receipt.requested_peak_cells.regrets==4 && receipt.commits==0 && store.failed(),
            "scheduled refusal before second allocation/quantization");
        return;
    }
    throw std::runtime_error("scheduled quantizer guard accepted surplus row");
}

void scheduled_export_guard(r::e::Store& store,r::h::History& history) {
    const auto d=store.regret_denominator_value(),q=store.average_denominator_value();
    const std::array<Integer,4> zero{},a{q/4,q/4,q/4,q/4};
    {
        auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
        const auto id=lease.frozen_policy(history.root(),0,0).id;
        lease.seal_raw_walk(1,4,1);
        lease.stage(id,zero,a,q,d);
    }
    store.commit();
    std::size_t callbacks=0;
    try {store.visit_committed([&](auto,auto,auto,auto){++callbacks;});}
    catch (const r::e::Error& error) {
        const auto& receipt=store.receipt();
        t::require(error.kind()==r::e::ErrorKind::active_lease &&
            std::string_view(error.what())=="sparse committed export outside final schedule" &&
            callbacks==0 && receipt.export_calls==0 && receipt.commits==1 && store.failed(),
            "scheduled refusal before early export callback");
        return;
    }
    throw std::runtime_error("scheduled export guard accepted early export");
}

void scheduled_controls() {
    with_control_store(2,scheduled_quantizer_guard,true);
    with_control_store(2,scheduled_export_guard,true);
    std::cout<<"SCHEDULED_QUANTIZER_GUARD_PASS 1 4\nSCHEDULED_EXPORT_GUARD_PASS 1 0\n";
}

void leased_menu_guard(r::e::Store&,r::h::History& history,r::c::Catalog& catalog) {
    const auto info=history.decision_key(history.root());
    std::array<std::string_view,4> actions{};
    history.decision_actions(history.root(),actions);
    const auto first=catalog.resolve_view(history,history.root(),0,0,2,info.source,actions);
    const auto repeated=catalog.resolve_view(history,history.root(),0,0,2,info.source,actions);
    const auto second=catalog.resolve_view(history,history.root(),0,1,2,info.source,actions);
    const auto separate=catalog.view(first.id);
    t::require(first.id==repeated.id && first.id!=second.id && first.view.actor==0 &&
        first.view.holding_index==0 && second.view.holding_index==1 &&
        first.view.public_ordinal==separate.public_ordinal && first.view.source_menu_ref==info.source &&
        std::ranges::equal(first.view.actions,actions) && std::ranges::equal(separate.actions,actions) &&
        catalog.receipt().lookups==4 && catalog.receipt().information_rows_seen==2,
        "leased Catalog exact stable first/repeated/second holding identity");
    actions[0]="not-a-menu-token";
    try { (void)catalog.resolve_view(history,history.root(),0,0,2,info.source,actions); }
    catch (const r::c::Error& e) {
        t::require(e.kind()==r::c::ErrorKind::changed_menu && catalog.failed() &&
            catalog.receipt().information_rows_seen==2,"leased Catalog altered menu refusal");
        return;
    }
    throw std::runtime_error("leased Catalog accepted changed menu");
}
void leased_width_guard(r::e::Store&,r::h::History& history,r::c::Catalog& catalog) {
    std::array<std::string_view,5> actions{"a","b","c","d","e"};
    try {(void)catalog.resolve_view(history,history.root(),0,0,2,history.decision_key(history.root()).source,actions);}
    catch (const r::c::Error& e) {
        t::require(e.kind()==r::c::ErrorKind::changed_menu && catalog.failed() &&
            catalog.receipt().information_rows_seen==0 && catalog.receipt().public_blocks==0,
            "leased Catalog wide-menu refusal before publication");return;
    }
    throw std::runtime_error("leased Catalog accepted five actions");
}
void leased_foreign_guard(r::e::Store& store,r::h::History& history,r::c::Catalog& catalog) {
    r::c::Catalog foreign(history,{2,2},catalog.admitted_limits());
    std::array<std::string_view,4> actions{};
    history.decision_actions(history.root(),actions);
    const auto wrong=foreign.resolve_view(history,history.root(),0,0,2,history.decision_key(history.root()).source,actions).id;
    auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
    const auto local=lease.frozen_policy(history.root(),0,0).id;
    t::require(local!=wrong && catalog.receipt().lookups==1,"leased Catalog one validated lookup");
    lease.seal_raw_walk(1,4,1);
    const auto d=store.regret_denominator_value(),q=store.average_denominator_value();
    const std::array<Integer,4> raw{d,-d,0,0},zero{};
    try {lease.stage(wrong,raw,zero,q,d);}
    catch (const r::e::Error& e) {
        t::require(e.kind()==r::e::ErrorKind::row_or_menu && store.failed() &&
            !store.receipt().pending_rows && !store.receipt().commits && catalog.receipt().lookups==1,
            "leased Catalog foreign owner refusal before staging");return;
    }
    throw std::runtime_error("leased Catalog accepted foreign owner");
}
void leased_duplicate_guard(r::e::Store& store,r::h::History& history,r::c::Catalog& catalog) {
    auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
    const auto local=lease.frozen_policy(history.root(),0,0).id;
    lease.seal_raw_walk(1,4,1);
    const auto d=store.regret_denominator_value(),q=store.average_denominator_value();
    const std::array<Integer,4> raw{d,-d,0,0},zero{};
    lease.stage(local,raw,zero,q,d);
    try {lease.stage(local,raw,zero,q,d);}
    catch (const r::e::Error& e) {
        t::require(e.kind()==r::e::ErrorKind::duplicate_stage && store.failed() &&
            store.receipt().pending_rows==1 && !store.receipt().commits && catalog.receipt().lookups==1,
            "leased Catalog duplicate-stage refusal");return;
    }
    throw std::runtime_error("leased Catalog accepted duplicate stage");
}
void leased_catalog_controls() {
    with_control_store(2,leased_menu_guard,true,true);
    with_control_store(2,leased_width_guard,true,true);
    with_control_store(2,leased_foreign_guard,true,true);
    with_control_store(2,leased_duplicate_guard,true,true);
    std::cout<<"LEASED_CATALOG_IDENTITY_PASS 4 2\nLEASED_CATALOG_WIDTH_PASS 0\n"
        "LEASED_CATALOG_FOREIGN_PASS 1 0\nLEASED_CATALOG_DUPLICATE_PASS 1 1\n";
}

void direct_store_guard(r::e::Store& store,r::h::History& history,unsigned variant) {
    auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
    const auto id=lease.frozen_policy(history.root(),0,0).id;
    lease.seal_raw_walk(1,4,1);
    const auto d=store.regret_denominator_value(),q=store.average_denominator_value();
    std::array<Integer,4> rr{},aa{};
    std::string_view expected;
    if (variant==0) {aa={q/2,q/2,q/2,q/2};expected="direct role average mass outside zero or Q52";}
    else if (variant==1) {aa={q/4+1,q/4-1,q/4,q/4};expected="raw averages do not follow the leased policy";}
    else if (variant==2) {rr={d,0,0,0};expected="raw regret does not center on the leased policy";}
    else if (variant==3) {expected="sparse raw denominator outside exact fixed contract";}
    else {rr={17*d,-17*d,0,0};expected="direct role raw regret exceeds payoff bound";}
    try {lease.stage(id,rr,aa,variant==3?Integer(q/2):q,d);}
    catch (const r::e::Error& e) {
        const auto& receipt=store.receipt();
        t::require(e.kind()==r::e::ErrorKind::arithmetic && std::string_view(e.what())==expected && store.failed() &&
            receipt.pending_rows==0 && receipt.current_rows==0 && receipt.quantized_rows==0 && receipt.commits==0 &&
            receipt.requested_peak_cells.regrets==0 && receipt.requested_peak_cells.averages==0,
            "direct Store rejects invalid raw arithmetic before allocation");return;
    }
    throw std::runtime_error("direct Store accepted invalid raw arithmetic");
}

void direct_facade_guard(unsigned variant) {
    const auto model=resume::admit(r::PersistentCarrier::compact_continuous,true,true,r::e::role_five_epochs,
        true,true,true,true);
    with_checkpoint_owners(model,2,[&](const auto& source,auto& history,auto&,auto&,auto& owner) {
        const auto expected=variant==0?"raw regret does not center on the leased policy":
            variant==1?"role epoch average differs from authorized frozen units":
            variant==2?"direct role raw regret exceeds payoff bound":"role epoch unvisited/overbound regret";
        try {
            owner.apply_world(0,0,[&](r::Store::Epoch& epoch,const r::Certificate& sample) {
                const auto first=epoch.observe(history.root(),0,sample.holding_indices()[0]);
                std::optional<r::Store::Row> denied;
                if (variant==3) {
                    for (std::size_t a=0;a<source.nodes()[source.root()].edges.size();++a) {
                        const auto cursor=history.append_action(history.root(),a);
                        const auto& node=source.nodes()[history.source_node(cursor)];
                        if (node.state.phase==t::betting::Phase::decision && node.state.actor==1) {
                            denied=epoch.observe(cursor,1,sample.holding_indices()[1]);break;
                        }
                    }
                    t::require(denied.has_value(),"direct facade synthetic unvisited regret role");
                }
                epoch.finish_target(0);
                (void)epoch.observe(history.root(),0,sample.holding_indices()[0]);
                epoch.finish_target(1);epoch.seal();
                const Integer d=Integer(1)<<365;
                std::array<Integer,4> rr{};
                std::array<std::uint64_t,4> aa{};
                const auto& selected=variant==3?*denied:first;
                const auto k=selected.units.size();
                t::require(2<=k && k<=4,"direct facade synthetic row width");
                std::copy(selected.units.begin(),selected.units.end(),aa.begin());
                if (variant==0 || variant==3) rr[0]=d;
                else if (variant==1) ++aa[0];
                else rr[0]=17*d;
                epoch.stage(selected.token,std::span(rr).first(k),std::span(aa).first(k));
            });
        }catch(const std::exception& e) {
            const auto& receipt=owner.storage_receipt();
            t::require(std::string_view(e.what())==expected && owner.failed() &&
                receipt.pending_rows==0 && receipt.current_rows==0 && receipt.quantized_rows==0 &&
                receipt.commits==0 && owner.receipt().staged_rows==0,
                "direct role facade preserves authorization and exact Store centering");return;
        }
        throw std::runtime_error("direct role facade accepted invalid arithmetic");
    });
}
void direct_stage_controls() {
    for (unsigned i=0;i<5;++i)
        with_control_store(2,[&](auto& store,auto& history){direct_store_guard(store,history,i);},true,true,true);
    for (unsigned i=0;i<4;++i) direct_facade_guard(i);
    std::cout<<"DIRECT_STORE_MASS_PASS 0\nDIRECT_STORE_SHAPE_PASS 0\nDIRECT_STORE_CENTER_PASS 0\n"
        "DIRECT_STORE_DENOMINATOR_PASS 0\nDIRECT_STORE_REGRET_BOUND_PASS 0\nDIRECT_FACADE_CENTER_PASS 0\nDIRECT_FACADE_AVERAGE_PASS 0\n"
        "DIRECT_FACADE_REGRET_BOUND_PASS 0\nDIRECT_FACADE_UNVISITED_PASS 0\n";
}
void controls() {
    with_control_store(50,allocation_refusal);
    with_control_store(136,semantic_visits);
    std::cout<<"TYPED_PREALLOCATION_PASS 49 196 200\nSEMANTIC_VISITS_PASS 680 2720 4 8\n";
}
} // namespace

#ifndef OPENPOKER_ROLE_FIVE_WORLD_ENTRY
#define OPENPOKER_ROLE_FIVE_WORLD_ENTRY main
#endif
int OPENPOKER_ROLE_FIVE_WORLD_ENTRY(int argc,char** argv) {
    try {
        constexpr auto count=r::e::role_five_epochs;
#ifdef OPENPOKER_ROLE_PROOF9_QUALITY
        constexpr bool proof=true;
#else
        constexpr bool proof=false;
#endif
#ifdef OPENPOKER_ROLE_PROOF9_SCHEDULED
        constexpr bool scheduled=true;
        static_assert(proof);
#else
        constexpr bool scheduled=false;
#endif
#ifdef OPENPOKER_ROLE_PROOF9_LEASED_CATALOG
        constexpr bool leased=true;
        static_assert(proof && scheduled);
#else
        constexpr bool leased=false;
#endif
#ifdef OPENPOKER_ROLE_PROOF9_DIRECT_STAGE
        constexpr bool direct_stage=true;
        static_assert(leased);
#else
        constexpr bool direct_stage=false;
#endif
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
        namespace phase=openpoker::virtual_role_phase_diagnostics;
#if defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T16) || defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T32) || defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T56)
        // Named sampled diagnostic targets compile this historical entry
        // without invoking it. The sampled entry owns the active recorder.
        static_assert(leased);
#else
        static_assert(leased && count==phase::epochs);
#endif
        const bool phase_profile=argc==3 && std::string_view(argv[1])=="--profile-phases";
        const bool timed=argc==3 && (phase_profile || std::string_view(argv[1])=="--timed");
#else
        const bool timed=argc==3 && std::string_view(argv[1])=="--timed";
#endif
        t::require(argc==2 || (timed && scheduled),"one explicit five-world role request required");
        if (!timed && std::string_view(argv[1])=="--direct-stage-controls") {
            t::require(direct_stage,"direct stage controls require the direct target");
            direct_stage_controls();return 0;
        }
        if (!timed && std::string_view(argv[1])=="--leased-catalog-controls") {
            t::require(leased,"leased Catalog controls require the leased target");
            leased_catalog_controls();return 0;
        }
        if (std::string_view(argv[1])=="--scheduled-controls") {
            t::require(scheduled,"scheduled allocation controls require the scheduled target");
            scheduled_controls();return 0;
        }
        if (std::string_view(argv[1])=="--typed-controls") {
            t::require(!proof,"five-world allocation controls require the original target");
            controls();return 0;
        }
        const auto model=resume::admit(r::PersistentCarrier::compact_continuous,true,true,count,proof,scheduled,leased,direct_stage);
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
        // Separate diagnostic reservation: the exact historical solver frame
        // and numerical ledgers remain unchanged.
        t::require(model.work<=t::work_cap-phase::work && model.entries<=t::entries_cap-phase::entries &&
            model.payload<=t::payload_cap-phase::payload_bits &&
            phase::output_bytes<=4096,"role phase diagnostic reservation exceeds unchanged caps");
#endif
        Input input{std::filesystem::path(argv[timed?2:1])};
        input.magic(direct_stage?"OPLR9I04":leased?"OPLR9I03":scheduled?"OPLR9I02":proof?"OPLR9I01":"OPLR5I01");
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
            out.magic(direct_stage?"OPLR9E04":leased?"OPLR9E03":scheduled?"OPLR9E02":proof?"OPLR9E01":"OPLR5E01");
            write_model(out,model,profile,first,f::input_cap);
            words(out,seed);
            std::uint64_t parent=1'044'096;
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            phase::Recorder recorder;
#endif
            const auto begin=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            if (phase_profile) recorder.start(begin);
            {
                phase::Scope scope(phase_profile?&recorder:nullptr);
#endif
                write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            }
#endif
            const auto after_walk=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
            final_checkpoint(out,owner,catalog,history,chance,parent,count);
            const auto after_export=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
            out.magic("OPLR5S01");
            for (auto cells:{r::e::role_five_committed,r::e::role_five_resident,owner.storage_receipt().committed_cells,
                owner.storage_receipt().requested_peak_cells}) {
                words(out,std::array<std::uint64_t,3>{cells.regrets,cells.averages,cells.policies});
            }
            parent+=resume::typed_receipt_work+schedule.receipt(out);
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,
                direct_stage?"OPLR9F04":leased?"OPLR9F03":scheduled?"OPLR9F02":proof?"OPLR9F01":"OPLR5F01");
            if (timed) {
                const auto walk_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(after_walk-begin).count();
                const auto export_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(after_export-after_walk).count();
                t::require(walk_ns>0 && export_ns>0,"leased Catalog timing clock");
                std::cerr<<"ROLE_WALK_NS "<<walk_ns<<" ROLE_EXPORT_NS "<<export_ns<<'\n';
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
                if (phase_profile) recorder.emit(std::cerr,static_cast<std::uint64_t>(walk_ns));
#endif
            }
        });
        return 0;
    } catch (const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 2;
    }
}
