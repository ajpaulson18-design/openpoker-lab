#define OPENPOKER_ROLE_COLD_BUDGET32
#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_TRAINING_ENTRY openpoker_preserved_cold_main
#include "virtual_role_proof9_cold_training_probe.cpp"

namespace {
enum class QuotaControl {none,rows,slots,encounters,quantized};
resume::Budget32 quota_for(QuotaControl control) {
    resume::Budget32 quota;
    switch(control) {
    case QuotaControl::none:break;
    case QuotaControl::rows:quota.row_visits=203;quota.slot_visits=812;quota.quantized=203;break;
    case QuotaControl::slots:quota.slot_visits=546;break;
    case QuotaControl::encounters:quota.encounters=204;break;
    case QuotaControl::quantized:quota.quantized=1;break;
    }
    return quota;
}
QuotaControl parse_control(std::string_view s) {
    if(s=="--quota-rows")return QuotaControl::rows;
    if(s=="--quota-slots")return QuotaControl::slots;
    if(s=="--quota-encounters")return QuotaControl::encounters;
    if(s=="--quota-quantized")return QuotaControl::quantized;
    throw std::runtime_error("budget32 explicit quota control");
}
#ifdef OPENPOKER_ROLE_COLD_STAGE_TEST_CONTROLS
bool stage_test(std::string_view flag) {
    return flag=="--stage-duplicate-zero" || flag=="--stage-duplicate-retained" ||
        flag=="--stage-incomplete" || flag=="--stage-fresh-generation";
}
void stage_test_run(std::string_view flag,r::Store& owner,r::h::History& history) {
    auto& store=owner.numeric_stage_test_owner();
    const auto& d=store.regret_denominator_value();const auto& q=store.average_denominator_value();
    const std::array<Integer,4> absent{},nonempty{d,-d,0,0};
    if(flag=="--stage-fresh-generation") {
        for(std::size_t i=0;i<2;++i) {
            {
                auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
                const auto row=lease.frozen_policy(history.root(),0,0);
                t::require(row.units.size()==4,"stage control root menu");
                lease.seal_raw_walk(1,4,1);lease.stage(row.id,absent,absent,q,d);
            }
            store.commit();
        }
        t::require(!store.failed() && store.receipt().commits==2 && store.receipt().staged_rows==2 &&
            !store.receipt().current_rows && !store.receipt().pending_rows &&
            owner.cold_receipt().staged==2 && !owner.cold_receipt().writes,"stage mark retires with lease and zero rows count");
        std::cout<<"STAGE_CONTROL_PASS fresh-generation 2 2 0\n";return;
    }
    if(flag=="--stage-incomplete") {
        {
            auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
            const auto row=lease.frozen_policy(history.root(),0,0);
            const auto other=lease.frozen_policy(history.root(),0,1);
            t::require(row.id!=other.id && row.units.size()==4 && other.units.size()==4,"stage control distinct rows");
            lease.seal_raw_walk(2,8,2);lease.stage(row.id,absent,absent,q,d);
        }
        t::require(store.failed() && store.receipt().staged_rows==1 && !store.receipt().commits &&
            !owner.append_receipt().committed_extent,"stage incomplete sealed lease poisons without publishing");
        try {store.commit();}catch(const r::e::Error& e) {
            t::require(e.kind()==r::e::ErrorKind::failed_owner,"stage incomplete commit must fail closed");
            std::cout<<"STAGE_CONTROL_PASS incomplete 1 0 0\n";return;
        }
        throw std::runtime_error("stage incomplete lease committed");
    }
    const bool retained=flag=="--stage-duplicate-retained";
    auto lease=store.begin_epoch(r::e::ProposalLaw::true_joint);
    const auto row=lease.frozen_policy(history.root(),0,0);
    t::require(row.units.size()==4,"stage control root menu");
    lease.seal_raw_walk(1,4,1);lease.stage(row.id,retained?nonempty:absent,absent,q,d);
    try {lease.stage(row.id,retained?nonempty:absent,absent,q,d);}
    catch(const r::e::Error& e) {
        t::require(e.kind()==r::e::ErrorKind::duplicate_stage && store.failed() &&
            store.receipt().staged_rows==1 && store.receipt().pending_rows==static_cast<std::size_t>(retained) &&
            !store.receipt().commits && owner.cold_receipt().writes==static_cast<std::size_t>(retained) &&
            !owner.append_receipt().committed_extent,"stage duplicate rejected before another append or publication");
        std::cout<<"STAGE_CONTROL_PASS "<<(retained?"duplicate-retained":"duplicate-zero")<<" 1 0 "<<retained<<'\n';return;
    }
    throw std::runtime_error("stage duplicate accepted");
}
#endif
void refusal_receipt(const r::Store& owner,const Output& out) {
    const auto& x=owner.receipt();const auto& s=owner.storage_receipt();const auto& b=owner.cold_receipt();
    const auto& a=owner.append_receipt();
    t::require(owner.failed(),"budget32 refused owner must be poisoned");
    std::cerr<<"BUDGET32_REFUSAL";
    for(const auto n:std::array<std::uint64_t,14>{x.commits,x.encounters,x.frozen_reads,s.reads,
        s.staged_rows,s.staged_slots,s.quantized_rows,b.commits,b.staged,b.lookups,b.writes,
        a.committed_extent,b.file_extent,out.size()})std::cerr<<' '<<n;
    std::cerr<<'\n';
}
}

int main(int argc,char** argv) {
    try {
        constexpr auto count=r::e::role_budget_epochs;
        t::require(argc==3 || argc==4,"budget32 explicit request and fresh scratch directory required");
#ifdef OPENPOKER_ROLE_BUDGET32_TIMING
#ifdef OPENPOKER_ROLE_BUDGET32_PROFILE
        namespace role_phase=openpoker::virtual_role_phase_diagnostics;
        namespace cold_phase=openpoker::virtual_role_cold_profile;
        static_assert(role_phase::epochs==count);
        const bool profile_walk=argc==4 && std::string_view(argv[1])=="--profile-walk";
        const bool profile_cold=argc==4 && std::string_view(argv[1])=="--profile-cold";
        const bool timed=argc==4 && (profile_walk || profile_cold || std::string_view(argv[1])=="--timed");
#else
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
        namespace stage_phase=openpoker::virtual_role_stage_diagnostics;
        static_assert(stage_phase::epochs==count && stage_phase::max_rows==r::e::role_budget_rows &&
            stage_phase::max_epoch_rows==r::e::role_resume_stage_rows);
        const bool profile_stage=argc==4 && std::string_view(argv[1])=="--profile-stage";
        const bool timed=profile_stage || (argc==4 && std::string_view(argv[1])=="--timed");
#else
        const bool timed=argc==4 && std::string_view(argv[1])=="--timed";
#endif
#endif
#ifdef OPENPOKER_ROLE_COLD_STAGE_TEST_CONTROLS
        const bool stage_control=argc==4 && stage_test(argv[1]);
        const auto control=argc==4 && !timed && !stage_control?parse_control(argv[1]):QuotaControl::none;
#else
        const auto control=argc==4 && !timed?parse_control(argv[1]):QuotaControl::none;
#endif
#else
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
        const bool wrong_deck=argc==4 && std::string_view(argv[1])=="--wrong-deck";
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        const bool wrong_range=argc==4 && std::string_view(argv[1])=="--wrong-range";
        const auto control=argc==4 && !wrong_deck && !wrong_range?parse_control(argv[1]):QuotaControl::none;
#else
        const auto control=argc==4 && !wrong_deck?parse_control(argv[1]):QuotaControl::none;
#endif
#else
        const auto control=argc==4?parse_control(argv[1]):QuotaControl::none;
#endif
#endif
        const auto quota=quota_for(control);
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
        constexpr std::uint64_t expected_profile=7;
        const auto model=resume::admit_budget32(quota,r::PhysicalProofDomain::full52_suit_orbit);
        constexpr const char* request_magic="OPLR9I14",*frame_magic="OPLR9E14",*footer_magic="OPLR9F14";
        constexpr const char* domain_error="budget32 fixed full52 uniform suit orbit version/profile/lifetime/start";
#elif defined(OPENPOKER_ROLE_FULL52_UNIFORM)
        constexpr std::uint64_t expected_profile=6;
        const auto model=resume::admit_budget32(quota,r::PhysicalProofDomain::full52_uniform);
        constexpr const char* request_magic="OPLR9I13",*frame_magic="OPLR9E13",*footer_magic="OPLR9F13";
        constexpr const char* domain_error="budget32 fixed full52 uniform version/profile/lifetime/start";
#elif defined(OPENPOKER_ROLE_FULL52_SAMPLED)
        constexpr std::uint64_t expected_profile=5;
        const auto model=resume::admit_budget32(quota,r::PhysicalProofDomain::full52_expanded);
        constexpr const char* request_magic="OPLR9I12",*frame_magic="OPLR9E12",*footer_magic="OPLR9F12";
        constexpr const char* domain_error="budget32 fixed full52 expanded version/profile/lifetime/start";
#elif defined(OPENPOKER_ROLE_PROOF11_EXPANDED)
        constexpr std::uint64_t expected_profile=4;
        const auto model=resume::admit_budget32(quota,r::PhysicalProofDomain::eleven_expanded);
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
        constexpr const char* request_magic="OPLR9I11",*frame_magic="OPLR9E11",*footer_magic="OPLR9F11";
#elif defined(OPENPOKER_ROLE_COLD_COMPACT_APPEND)
        constexpr const char* request_magic="OPLR9I10",*frame_magic="OPLR9E10",*footer_magic="OPLR9F10";
#else
        constexpr const char* request_magic="OPLR9I09",*frame_magic="OPLR9E09",*footer_magic="OPLR9F09";
#endif
        constexpr const char* domain_error="budget32 fixed expanded proof11 version/profile/lifetime/start";
#elif defined(OPENPOKER_ROLE_PROOF11_SAMPLED)
        constexpr std::uint64_t expected_profile=3;
        const auto model=resume::admit_budget32(quota,r::PhysicalProofDomain::eleven);
        constexpr const char* request_magic="OPLR9I08",*frame_magic="OPLR9E08",*footer_magic="OPLR9F08";
        constexpr const char* domain_error="budget32 fixed proof11 version/profile/lifetime/start";
#else
        constexpr std::uint64_t expected_profile=2;
        const auto model=resume::admit_budget32(quota);
        constexpr const char* request_magic="OPLR9I07",*frame_magic="OPLR9E07",*footer_magic="OPLR9F07";
        constexpr const char* domain_error="budget32 fixed proof9 version/profile/lifetime/start";
#endif
#ifdef OPENPOKER_ROLE_BUDGET32_TIMING
        // Diagnostic-only bounded reservation, separate from the unchanged
        // numerical/wire model. Cold measurements are mutually exclusive
        // with the world-mark observer. At most 7*rows+epochs phase calls
        // (two clock reads each); reserve 64 units per call plus fixed marks,
        // observer state and bounded diagnostic stderr. No production cap changes.
#ifdef OPENPOKER_ROLE_BUDGET32_PROFILE
        constexpr std::uint64_t diagnostic_work=1'000'000,diagnostic_entries=1024,diagnostic_bits=65536;
        static_assert(sizeof(role_phase::Recorder)+sizeof(cold_phase::Recorder)<=8192);
        t::require(quota.row_visits<=r::e::role_budget_rows &&
            64*(7*quota.row_visits+count)+role_phase::work<=diagnostic_work &&
            role_phase::output_bytes<=12288,"budget32 diagnostic fixed geometry");
#else
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
        constexpr auto diagnostic_work=stage_phase::work,diagnostic_entries=stage_phase::entries,
            diagnostic_bits=stage_phase::payload_bits;
#else
        constexpr std::uint64_t diagnostic_work=1024,diagnostic_entries=32,diagnostic_bits=2048;
#endif
#endif
        t::require(model.work<=t::work_cap-diagnostic_work && model.entries<=t::entries_cap-diagnostic_entries &&
            model.payload<=t::payload_cap-diagnostic_bits,"budget32 diagnostic reservation exceeds unchanged caps");
#endif
        Input input{std::filesystem::path(argv[argc==4?2:1])};
        input.magic(request_magic);
        const auto version=input.word(),profile=input.word(),requested=input.word(),first=input.word();
        t::require(version==1 && profile==expected_profile && requested==count && first==0,domain_error);
        std::array<std::uint64_t,4> seed{},ascending{};
        for(auto& word:seed)word=input.word();
        input.end();
        for(std::size_t i=0;i<32;++i)ascending[i/8]|=static_cast<std::uint64_t>(i)<<(8*(i%8));
        t::require(seed==std::array<std::uint64_t,4>{} || seed==ascending ||
            std::all_of(seed.begin(),seed.end(),[](auto x){return x==std::numeric_limits<std::uint64_t>::max();}),
            "budget32 fixed study seed");
        t::require(control==QuotaControl::none || seed==ascending,"budget32 controls require fixed ascending seed");
        const auto dir=std::filesystem::absolute(std::filesystem::path(argv[argc==4?3:2]));
        t::require(dir.native().size()<=1024 && std::filesystem::is_directory(dir.parent_path()) &&
            !std::filesystem::is_symlink(dir.parent_path()) && !std::filesystem::exists(dir) &&
            !std::filesystem::is_symlink(dir) && std::filesystem::create_directory(dir),"budget32 fresh bounded scratch directory");
        auto backing=std::make_unique<r::e::cold::Owner>(dir/"rows.bin",r::e::cold_limits(model.role.storage_limits));
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        if(wrong_range) {
            with_checkpoint_owners(model,profile,[](const auto&,auto&,auto&,auto&,auto&) {
                throw std::runtime_error("full52 wrong-range control unexpectedly admitted");
            },std::move(backing),false,true);
            throw std::runtime_error("full52 wrong-range control unexpectedly returned");
        }
        t::require(!wrong_deck,"full52 uniform wrong-deck control is unsupported");
#else
        if(wrong_deck) {
            with_checkpoint_owners(model,profile,[](const auto&,auto&,auto&,auto&,auto&) {
                throw std::runtime_error("full52 wrong-deck control unexpectedly admitted");
            },std::move(backing),true);
            throw std::runtime_error("full52 wrong-deck control unexpectedly returned");
        }
#endif
#endif
        SeededSchedule<count> schedule(profile,first,seed);
        with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
#ifdef OPENPOKER_ROLE_COLD_STAGE_TEST_CONTROLS
            if(stage_control){stage_test_run(argv[1],owner,history);return;}
#endif
            Output out(model.output,dir/"wire.bin");
            out.magic(frame_magic);write_model(out,model,profile,first,f::input_cap);words(out,seed);
            std::uint64_t parent=1044096;
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
            parent+=512+128*2652;
#endif
#ifdef OPENPOKER_ROLE_BUDGET32_TIMING
            const auto begin=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
#endif
#ifdef OPENPOKER_ROLE_BUDGET32_PROFILE
            role_phase::Recorder role_recorder;
            cold_phase::Recorder cold_recorder;
            if(profile_walk)role_recorder.start(begin);
#endif
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
            std::optional<stage_phase::Recorder> stage_recorder;
            if(profile_stage)stage_recorder.emplace(begin);
#endif
            try {
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
                stage_phase::Scope stage_scope(stage_recorder?&*stage_recorder:nullptr);
#endif
#ifdef OPENPOKER_ROLE_BUDGET32_PROFILE
                role_phase::Scope role_scope(profile_walk?&role_recorder:nullptr);
                cold_phase::Scope cold_scope(profile_cold?&cold_recorder:nullptr);
#endif
                write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);
            }
            catch(...){
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
                if(owner.failed())refusal_receipt(owner,out);
#else
                if(control!=QuotaControl::none)refusal_receipt(owner,out);
#endif
                throw;
            }
            t::require(control==QuotaControl::none,"budget32 reduced-quota control unexpectedly completed");
#ifdef OPENPOKER_ROLE_BUDGET32_TIMING
            const auto after_walk=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
#endif
            final_checkpoint(out,owner,catalog,history,chance,parent,count);
#ifdef OPENPOKER_ROLE_BUDGET32_TIMING
            const auto after_export=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
#endif
            const auto& s=owner.storage_receipt();const auto& x=owner.receipt();
            const r::e::TypedCells logical_limit{quota.slot_visits,quota.slot_visits,quota.slot_visits};
            out.magic("OPLR32S1");
            for(auto cells:{logical_limit,logical_limit,s.committed_cells,s.requested_peak_cells})
                words(out,std::array<std::uint64_t,3>{cells.regrets,cells.averages,cells.policies});
            parent+=resume::typed_receipt_work+schedule.receipt(out);
            const auto& b=owner.cold_receipt();const auto& m=owner.cold_metrics();const auto& f=model.role.storage;
            out.magic("OPLCRB01");words(out,b.values());
            words(out,std::array<std::uint64_t,4>{m.peak_cached_records,m.peak_cached_present,m.peak_cache_bytes,m.codec_work});
            const auto& c=f.backing;
            words(out,std::array<std::uint64_t,11>{c.work,c.metadata_bytes,c.numeric_bytes,c.file_bytes,
                c.lookup_calls,c.read_records,c.write_records,c.export_rows,c.export_calls,f.codec_work,f.backing_bytes});
            parent+=512;
            const auto& a=owner.append_receipt();
            out.magic("OPLCRA01");words(out,a.values());parent+=256;
            const auto complete_size=out.size()+resume::budget32_receipt_bytes+24;
            out.magic("OPLRB320");
            words(out,std::array<std::uint64_t,12>{quota.row_visits,quota.slot_visits,quota.encounters,quota.quantized,
                model.role_limits.encounters,r::e::role_proof9_quantized_rows_per_epoch,
                s.staged_rows,s.staged_slots,x.encounters,s.quantized_rows,
                resume::budget32_spool_bytes,complete_size});
            parent+=resume::budget32_receipt_work;
            t::require(s.commits==count && x.commits==count && b.commits==count &&
                s.staged_rows<=quota.row_visits && s.staged_slots<=quota.slot_visits &&
                x.encounters<=quota.encounters && s.quantized_rows<=quota.quantized &&
                x.staged_rows==s.staged_rows && x.staged_slots==s.staged_slots &&
                x.frozen_reads==s.reads && s.reads==s.staged_rows && b.staged==s.staged_rows && b.lookups==s.reads &&
                b.visible==s.current_rows && b.export_rows==b.visible && b.exports==1 &&
                s.committed_cells.fits(logical_limit) && s.requested_peak_cells.fits(logical_limit) &&
                a.read_seeks==b.reads && a.write_seeks<=count && a.committed_extent==b.file_extent &&
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
                b.reads<=c.read_records && b.hits+b.visible<=b.lookups &&
                c.read_records==c.lookup_calls &&
#endif
                b.file_extent==b.write_bytes &&
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
                b.visible*r::e::cold::compact::minimum<=a.live_bytes &&
                a.live_bytes<=b.visible*r::e::cold::compact::maximum &&
                b.file_extent<=b.writes*r::e::cold::compact::maximum &&
#else
                a.live_bytes==b.visible*r::e::cold::record_bytes &&
#endif
                b.work<=c.work && m.codec_work<=f.codec_work &&
                s.work+s.quantizer_work+x.own_work+b.work<=model.component && complete_size<=model.output,
                "budget32 actual complete composed ledger");
            owner.finish_cold();
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,footer_magic);
#ifdef OPENPOKER_ROLE_BUDGET32_TIMING
            if(timed) {
                const auto walk_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(after_walk-begin).count();
                const auto export_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(after_export-after_walk).count();
                t::require(walk_ns>0 && walk_ns<=120000000000LL && export_ns>0 && export_ns<=120000000000LL,
                    "budget32 diagnostic inclusive clock bounds");
                std::cerr<<"ROLE_COLD_WALK_NS "<<walk_ns<<" ROLE_COLD_EXPORT_NS "<<export_ns<<'\n';
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
                if(stage_recorder)stage_recorder->emit(std::cerr,static_cast<std::uint64_t>(walk_ns),s.staged_rows);
#endif
#ifdef OPENPOKER_ROLE_BUDGET32_PROFILE
                if(profile_walk)role_recorder.emit(std::cerr,static_cast<std::uint64_t>(walk_ns));
                if(profile_cold) {
                    std::cerr<<"ROLE_COLD_PHASES";
                    for(std::size_t i=0;i<cold_phase::count;++i)
                        std::cerr<<' '<<cold_recorder.calls[i]<<' '<<cold_recorder.nanoseconds[i];
                    std::cerr<<'\n';
                }
#endif
            }
#endif
        },std::move(backing));
        return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
