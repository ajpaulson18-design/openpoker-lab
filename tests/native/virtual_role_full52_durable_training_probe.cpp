// Opt-in named complete full52 uniform orbit trainer with one externally
// authenticated cold generation per independently bounded batch.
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
#define OPENPOKER_ROLE_COLD_TRAINING_ENTRY openpoker_preserved_durable_cold_main
#include "virtual_role_proof9_cold_training_probe.cpp"
#include "../../native/virtual_role_durable_snapshot.hpp"
#if defined(OPENPOKER_ROLE_DURABLE_WALK_PROFILE) && (!defined(OPENPOKER_ROLE_DURABLE_PHASE_TIMING) || !defined(OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN) || !defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T16))
#error "durable walk observer requires the named sequential T16 timing target"
#endif
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
#include <chrono>
#endif

namespace {
namespace durable=openpoker::virtual_role_durable_snapshot;
using Plan=r::e::DurableBatchLimits;
using Cold=r::e::cold::Owner;

#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
// Exactly one active phase at a time. Nanosecond timestamps are measured
// from one origin; adjacent differences telescope to the inclusive total.
class DurablePhaseTiming {
public:
    enum class Phase : std::size_t {
        request, cold_open, setup, walk, terminal_export_receipt,
        cold_close, candidate, remaining_publication, count
    };

    void mark(Phase next) {
        account(timestamp());
        active_=next;
    }

    void finish() {
        const auto total=timestamp();
        account(total);
        t::require(total>0,"durable timing positive inclusive duration");
        std::int64_t sum=0;
        for(const auto value:elapsed_) {
            t::require(value>=0 && value<=total-sum,"durable timing disjoint phase bounds");
            sum+=value;
        }
        t::require(sum==total,"durable timing complete phase partition");
        std::cerr<<"DURABLE_TIMING_V1"<<std::dec;
        for(const auto value:elapsed_)std::cerr<<' '<<value;
        std::cerr<<' '<<total<<'\n';
    }

private:
    using Clock=std::chrono::steady_clock;

    std::int64_t timestamp() const {
        return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start_).count();
    }

    void account(std::int64_t now) {
        t::require(now>=last_,"durable steady-clock monotonic timestamp");
        elapsed_[static_cast<std::size_t>(active_)]+=now-last_;
        last_=now;
    }

    const Clock::time_point start_=Clock::now();
    std::int64_t last_=0;
    Phase active_=Phase::request;
    std::array<std::int64_t,static_cast<std::size_t>(Phase::count)> elapsed_{};
};
#endif

#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
namespace phase=openpoker::virtual_role_phase_diagnostics;
class DurableWalkProfile final {
    phase::Recorder recorder_{};
    phase::Clock::time_point origin_{};
    std::uint64_t whole_ns_=0;
    bool enabled_=false;
public:
    explicit DurableWalkProfile(bool enabled):enabled_(enabled) {}
    void begin() {
        if(enabled_) {
            origin_=phase::Clock::now();
            recorder_.start(origin_);
        }
    }
    phase::Recorder* active() {return enabled_?&recorder_:nullptr;}
    void finish() {
        if(enabled_) {
            const auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(phase::Clock::now()-origin_).count();
            t::require(elapsed>0 && static_cast<std::uint64_t>(elapsed)<=phase::maximum_ns,"durable walk observer elapsed bound");
            whole_ns_=static_cast<std::uint64_t>(elapsed);
        }
    }
    void emit() const {if(enabled_)recorder_.emit(std::cerr,whole_ns_);}
    static void admit(const f::Forecast& model) {
        t::require(model.work<=t::work_cap-phase::work && model.entries<=t::entries_cap-phase::entries &&
            model.payload<=t::payload_cap-phase::payload_bits && phase::output_bytes<=4096,
            "durable walk observer separate bounded admission");
    }
};
static_assert(sizeof(DurableWalkProfile)<=2048);
#endif

std::array<unsigned char,32> identity_digest(std::string_view label) {
    r::e::cold::BatchHasher hash;
    for(unsigned char byte:label)hash.add(std::span(&byte,1));
    const auto words=hash.finish();
    std::array<unsigned char,32> result{};
    for(std::size_t i=0;i<result.size();++i)result[i]=static_cast<unsigned char>(words[i/8]>>(8*(i%8)));
    return result;
}
durable::Identity generation_identity(const std::array<std::uint64_t,4>& seed) {
    return {identity_digest("OpenPoker fixed 1105 betting occurrences full52 all ordered uniform holdings v1"),
        identity_digest("OpenPoker full52 physical domain6 visible suit orbit profile7 Q52 R365 A52 durable v1"),
        SeededSchedule<32>::seed_bytes(seed)};
}
std::vector<unsigned char> read_generation(const std::filesystem::path& path) {
    t::require(std::filesystem::is_regular_file(path) && !std::filesystem::is_symlink(path),
        "durable trainer regular manifest file");
    const auto n=std::filesystem::file_size(path);
    t::require(n>=durable::fixed_bytes && n<=durable::fixed_bytes+64*1600,
        "durable trainer bounded manifest extent");
    std::vector<unsigned char> bytes(static_cast<std::size_t>(n));
    std::ifstream in(path,std::ios::binary);
    in.read(reinterpret_cast<char*>(bytes.data()),static_cast<std::streamsize>(n));
    t::require(bool(in) && in.peek()==std::char_traits<char>::eof(),"durable trainer exact manifest extent");
    return bytes;
}
void write_generation(const std::filesystem::path& path,std::span<const unsigned char> bytes) {
    t::require(!std::filesystem::exists(path) && !std::filesystem::is_symlink(path),
        "durable trainer candidate path must be fresh");
    std::ofstream out(path,std::ios::binary|std::ios::out);
    t::require(bool(out),"durable trainer candidate open");
    out.write(reinterpret_cast<const char*>(bytes.data()),static_cast<std::streamsize>(bytes.size()));
    out.close();
    t::require(bool(out),"durable trainer candidate exact write");
}
void write_durable_state(Output& out,r::Store& owner,r::c::Catalog& catalog,r::h::History& history,
        p::PreparedPublicChance& chance,const Plan& plan,std::size_t local_epochs,std::uint64_t& parent) {
    const auto& s=owner.storage_receipt();
    t::require(s.commits==local_epochs && s.export_calls==0 &&
        s.current_rows<=plan.persistent_rows && s.current_slots<=plan.persistent_slots,
        "durable trainer local commits and persistent state census");
    if(plan.terminal_export) {
        out.magic("OPLRCP05");
        words(out,std::array<std::uint64_t,6>{plan.absolute_start+local_epochs,s.current_rows,s.current_slots,365,52,t::grid});
        parent+=512;
        std::size_t rows=0,slots=0;
        owner.visit_committed_cold([&](const r::e::cold::Record& record) {
            const auto shape=r::e::cold::shape_of(record);
            ++rows;slots+=shape.actions;parent+=128+64*shape.actions;
            for(std::size_t at=0;at<r::e::cold::descriptor_bytes+shape.actions*r::e::cold::action_bytes;at+=8)
                out.word(r::e::cold::word(record,at));
        });
        t::require(rows==s.current_rows && slots==s.current_slots,
            "durable trainer exact exported retained census");
    }
    out.magic("OPLRDR01");
    const auto& x=owner.receipt();const auto& c=catalog.receipt();const auto& q=chance.receipt();
    words(out,std::array<std::uint64_t,9>{x.own_work,x.encounters,x.frozen_reads,x.cache_hits,x.staged_rows,x.staged_slots,x.commits,x.peak_cache_rows,x.peak_cache_slots});
    words(out,std::array<std::uint64_t,15>{s.work,s.reads,s.staged_rows,s.staged_slots,s.commits,s.quantizer_work,s.quantized_rows,
        s.export_calls,s.export_rows,s.export_slots,s.current_rows,s.pending_rows,s.current_slots,s.pending_slots,s.peak_payload_bits});
    words(out,std::array<std::uint64_t,8>{c.work,c.lookups,c.public_blocks,c.information_rows_seen,c.action_slots_seen,c.menus,c.metadata_entries,c.metadata_payload_bits});
    out.word(history.receipt().work);
    words(out,std::array<std::uint64_t,3>{q.modeled_work,q.rank_calls,q.joint_ticket_queries});
}
template<std::size_t Count>
void train_batch(const std::filesystem::path& dir,const Plan& plan,const durable::Identity& identity,
        const std::array<std::uint64_t,4>& seed,const durable::Digest& trusted,
        const resume::Budget32& quota,const f::Forecast& model,std::unique_ptr<Cold> backing,
        std::uint64_t manifest_input_work
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        ,DurablePhaseTiming& timing
#endif
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
        ,DurableWalkProfile& profile
#endif
        ) {
    const auto first=plan.absolute_start;
    const auto ending=first+Count;
    SeededSchedule<Count> schedule(7,first,seed);
    with_checkpoint_owners(model,7,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
        Output out(model.output,dir/(first?"wire48.bin":"wire32.bin"));
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        out.magic("OPLR9E19");
#elif defined(OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN)
        out.magic("OPLR9E17");
#elif defined(OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION)
        out.magic("OPLR9E16");
#else
        out.magic("OPLR9E15");
#endif
        write_model(out,model,7,first,f::input_cap);words(out,seed);
        out.magic("OPLRDP01");
        words(out,std::array<std::uint64_t,13>{Count,first,plan.terminal_export,quota.row_visits,quota.slot_visits,
            quota.encounters,quota.quantized,plan.persistent_rows,plan.persistent_slots,plan.prior_indexed,
            plan.prior_live,plan.prior_slots,plan.prior_extent});
        words(out,trusted);
        std::uint64_t parent=1044096+512+128*2652+manifest_input_work;
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::walk);
#endif
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
        static_assert(Count==phase::epochs);
        profile.begin();
        {
            phase::Scope observer(profile.active());
#endif
            write_seeded_worlds(out,source,history,owner,model,schedule,parent,static_cast<unsigned>(first+1));
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
        }
        profile.finish();
#endif
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::terminal_export_receipt);
#endif
        write_durable_state(out,owner,catalog,history,chance,plan,Count,parent);
        const auto& s=owner.storage_receipt();const auto& x=owner.receipt();
        out.magic("OPLR32S1");
        const r::e::TypedCells logical_limit{plan.persistent_slots,plan.persistent_slots,plan.persistent_slots};
        for(auto cells:{logical_limit,logical_limit,s.committed_cells,s.requested_peak_cells})
            words(out,std::array<std::uint64_t,3>{cells.regrets,cells.averages,cells.policies});
        parent+=resume::typed_receipt_work+schedule.receipt(out);
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::cold_close);
#endif
        auto [candidate,cold_digest]=owner.close_cold_batch();
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::candidate);
#endif
        const durable::Manifest manifest{identity,std::move(candidate),cold_digest};
        const auto& snapshot=manifest.snapshot;
        const auto raw=durable::encode(manifest);
        const auto digest=durable::digest(raw);
        parent+=resume::durable_manifest_phase_work(snapshot.entries.size());
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::remaining_publication);
#endif
        const auto& b=owner.cold_receipt();const auto& a=owner.append_receipt();const auto& m=owner.cold_metrics();
        const auto& c=model.role.storage.backing;const auto& fcast=model.role.storage;
        const auto& br=owner.cold_batch_receipt();
        out.magic("OPLCRB01");words(out,b.values());
        words(out,std::array<std::uint64_t,4>{m.peak_cached_records,m.peak_cached_present,m.peak_cache_bytes,m.codec_work});
        words(out,std::array<std::uint64_t,11>{c.work,c.metadata_bytes,c.numeric_bytes,c.file_bytes,c.lookup_calls,c.read_records,
            c.write_records,c.export_rows,c.export_calls,fcast.codec_work,fcast.backing_bytes});
        out.magic("OPLCRA01");words(out,a.values());
        out.magic("OPLRDB01");
        words(out,std::array<std::uint64_t,14>{br.reopen_hash_bytes,br.reopen_hash_entries,br.snapshot_hash_bytes,br.snapshot_hash_entries,
            br.restored_entries,br.validated_live_records,br.restored_census_work,br.restored_shape_visits,snapshot.absolute_end,snapshot.extent,snapshot.live_bytes,snapshot.visible,
            snapshot.entries.size(),raw.size()});
        words(out,digest);
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
        out.magic("OPLRSS01");
        words(out,std::array<std::uint64_t,6>{br.sequential_bytes,br.sequential_reads,br.sequential_seeks,
            br.sequential_live_bytes,br.sequential_sorted_entries,br.sequential_order_work});
        parent+=resume::sequential_receipt_work;
#endif
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        t::require(s.fresh_average_rows<=s.staged_rows && s.fresh_average_slots<=s.staged_slots &&
            s.fresh_average_payload<=s.fresh_average_rows*4096,"fresh average exact bounded Stage receipt");
        out.magic("OPLRFA01");
        words(out,std::array<std::uint64_t,3>{s.fresh_average_rows,s.fresh_average_slots,s.fresh_average_payload});
        parent+=resume::fresh_average_receipt_work;
#endif
        parent+=resume::durable_metadata_work;
        t::require(!owner.failed() && x.commits==Count && s.commits==Count && b.commits==Count &&
            s.staged_rows<=quota.row_visits && s.staged_slots<=quota.slot_visits && x.encounters<=quota.encounters &&
            s.quantized_rows<=quota.quantized && b.staged==s.staged_rows && b.lookups==s.reads &&
            b.visible==s.current_rows && b.exports==static_cast<unsigned>(plan.terminal_export) &&
            b.export_rows==(plan.terminal_export?b.visible:0) && snapshot.absolute_end==ending &&
            snapshot.entries.size()==b.directory && snapshot.visible==b.visible &&
            a.committed_extent==b.file_extent && snapshot.extent==b.file_extent &&
            b.file_extent==plan.prior_extent+b.write_bytes && b.reads<=c.read_records &&
            b.hits+b.visible<=b.lookups+plan.prior_live &&
            s.committed_cells.fits(logical_limit) && s.requested_peak_cells.fits(logical_limit) &&
            b.work<=c.work && m.codec_work<=fcast.codec_work &&
            s.work+s.quantizer_work+x.own_work+b.work<=model.component &&
            parent<=model.parent && history.receipt().work<=model.history &&
            catalog.receipt().work<=model.catalog.max_work && chance.receipt().modeled_work==model.chance &&
            out.size()+24<=model.output,
            "durable trainer complete composed local and persistent ledgers");
        // Output remains private until the complete candidate and all caps pass.
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::candidate);
#endif
        write_generation(dir/(first?"manifest48.bin":"manifest32.bin"),raw);
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::remaining_publication);
#endif
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLR9F19");
#elif defined(OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN)
        publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLR9F17");
#elif defined(OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION)
        publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLR9F16");
#else
        publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLR9F15");
#endif
    },std::move(backing));
}
}
int main(int argc,char** argv) try {
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
    DurablePhaseTiming timing;
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
    const bool profile_enabled=argc==4 && std::string_view(argv[3])=="--profile-phases";
    DurableWalkProfile walk_observer(profile_enabled);
#endif
    // Include the existing request and all owner-local cleanup before emitting
    // timing. The untimed translation unit retains its original scope.
    {
#endif
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
    t::require(argc==3 || profile_enabled,"durable walk observer explicit request, directory and optional flag");
#else
    t::require(argc==3,"durable trainer bounded request and generation directory required");
#endif
    Input input{std::filesystem::path(argv[1])};
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
    input.magic("OPLR9I19");
#elif defined(OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN)
    input.magic("OPLR9I17");
#elif defined(OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION)
    input.magic("OPLR9I16");
#else
    input.magic("OPLR9I15");
#endif
    const auto version=input.word(),profile=input.word(),count=input.word(),first=input.word();
#ifdef OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION
    t::require(version==1 && profile==7 && count==16 && first==32,
        "durable intermediate exact version profile and absolute batch schedule");
#else
    t::require(version==1 && profile==7 && ((count==32 && first==0)||(count==16 && first==32)),
        "durable trainer exact version profile and absolute batch schedule");
#endif
    std::array<std::uint64_t,4> seed{},ascending{};
    for(auto& word:seed)word=input.word();
    durable::Digest trusted{};
    for(auto& word:trusted)word=input.word();
    input.end();
    for(std::size_t i=0;i<32;++i)ascending[i/8]|=static_cast<std::uint64_t>(i)<<(8*(i%8));
    t::require(seed==std::array<std::uint64_t,4>{} || seed==ascending ||
        std::all_of(seed.begin(),seed.end(),[](auto x){return x==std::numeric_limits<std::uint64_t>::max();}),
        "durable trainer fixed study seed");
    const auto identity=generation_identity(seed);
    const auto dir=std::filesystem::absolute(std::filesystem::path(argv[2]));
    t::require(dir.native().size()<=1024 && std::filesystem::is_directory(dir.parent_path()) &&
        !std::filesystem::is_symlink(dir.parent_path()),"durable trainer bounded parent");
    Plan plan{};plan.enabled=true;plan.absolute_start=first;plan.persistent_rows=1600;plan.persistent_slots=4200;
#ifdef OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION
    plan.terminal_export=false;
#else
    plan.terminal_export=first!=0;
#endif
    resume::Budget32 quota;
#ifndef OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION
    if(!first) {
        quota.row_visits=1100;quota.slot_visits=3000;quota.encounters=1250;quota.quantized=450;
        t::require(trusted==durable::Digest{} && !std::filesystem::exists(dir) && !std::filesystem::is_symlink(dir),
            "durable trainer fresh generation and zero predecessor digest");
        const auto model=resume::admit_durable_batch(count,plan,quota);
        t::require(std::filesystem::create_directory(dir),"durable trainer fresh directory");
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::cold_open);
#endif
        auto backing=std::make_unique<Cold>(dir/"rows.bin",r::e::cold_limits(model.role.storage_limits),r::e::cold_plan(model.role.storage_limits));
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::setup);
#endif
        train_batch<32>(dir,plan,identity,seed,trusted,quota,model,std::move(backing),0
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
            ,timing
#endif
            );
    } else
#endif
    {
        quota.row_visits=400;quota.slot_visits=1100;quota.encounters=450;quota.quantized=180;
        t::require(std::filesystem::is_directory(dir) && !std::filesystem::is_symlink(dir) &&
            !std::filesystem::exists(dir/"manifest48.bin") && !std::filesystem::is_symlink(dir/"manifest48.bin") &&
            !std::filesystem::exists(dir/"wire48.bin") && !std::filesystem::is_symlink(dir/"wire48.bin"),
            "durable trainer existing prior and fresh candidate");
        const auto raw=read_generation(dir/"manifest32.bin");
        const auto manifest=durable::decode(raw,trusted,identity,first);
        const auto& snap=manifest.snapshot;
        plan.prior_indexed=snap.entries.size();plan.prior_live=snap.visible;plan.prior_extent=snap.extent;
        for(const auto& entry:snap.entries)if(entry.present)plan.prior_slots+=entry.shape.actions;
        const auto model=resume::admit_durable_batch(count,plan,quota);
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
        DurableWalkProfile::admit(model);
#endif
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::cold_open);
#endif
        auto backing=std::make_unique<Cold>(dir/"rows.bin",r::e::cold_limits(model.role.storage_limits),
            r::e::cold_plan(model.role.storage_limits),snap,manifest.cold_digest);
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
        timing.mark(DurablePhaseTiming::Phase::setup);
#endif
        train_batch<16>(dir,plan,identity,seed,trusted,quota,model,std::move(backing),resume::durable_manifest_phase_work(snap.entries.size())
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
            ,timing
#endif
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
            ,walk_observer
#endif
            );
    }
#ifdef OPENPOKER_ROLE_DURABLE_PHASE_TIMING
    }
    timing.finish();
#endif
#ifdef OPENPOKER_ROLE_DURABLE_WALK_PROFILE
    walk_observer.emit();
#endif
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
