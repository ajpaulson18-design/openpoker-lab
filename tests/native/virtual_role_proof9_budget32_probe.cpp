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
        const auto control=argc==4?parse_control(argv[1]):QuotaControl::none;
        const auto quota=quota_for(control);
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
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
        SeededSchedule<count> schedule(profile,first,seed);
        with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
            Output out(model.output,dir/"wire.bin");
            out.magic(frame_magic);write_model(out,model,profile,first,f::input_cap);words(out,seed);
            std::uint64_t parent=1044096;
            try {write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);}
            catch(...){
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
                if(owner.failed())refusal_receipt(owner,out);
#else
                if(control!=QuotaControl::none)refusal_receipt(owner,out);
#endif
                throw;
            }
            t::require(control==QuotaControl::none,"budget32 reduced-quota control unexpectedly completed");
            final_checkpoint(out,owner,catalog,history,chance,parent,count);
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
                b.file_extent==b.write_bytes && a.live_bytes==b.visible*r::e::cold::record_bytes &&
                b.work<=c.work && m.codec_work<=f.codec_work &&
                s.work+s.quantizer_work+x.own_work+b.work<=model.component && complete_size<=model.output,
                "budget32 actual complete composed ledger");
            owner.finish_cold();
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,footer_magic);
        },std::move(backing));
        return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
