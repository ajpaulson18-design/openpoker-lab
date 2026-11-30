#define OPENPOKER_ROLE_COLD_STORE_BACKING
#define OPENPOKER_ROLE_FIVE_WORLD_ENTRY openpoker_preserved_direct_main
#include "virtual_role_proof9_direct_stage_probe.cpp"

int main(int argc,char** argv) {
    try {
        constexpr auto count=r::e::role_five_epochs;
        t::require(argc==3,"explicit proof9 cold training request and fresh scratch directory required");
        const auto model=resume::admit(r::PersistentCarrier::compact_continuous,true,true,count,true,true,true,true,true);
        Input input{std::filesystem::path(argv[1])};
        input.magic("OPLR9I05");
        const auto version=input.word(),profile=input.word(),requested=input.word(),first=input.word();
        t::require(version==1 && profile==2 && requested==count && first==0,"cold proof9 bounded lifetime and start");
        std::array<std::uint64_t,4> seed{},ascending{};
        for(auto& word:seed)word=input.word();
        input.end();
        for(std::size_t i=0;i<32;++i)ascending[i/8]|=static_cast<std::uint64_t>(i)<<(8*(i%8));
        t::require(seed==std::array<std::uint64_t,4>{} || seed==ascending ||
            std::all_of(seed.begin(),seed.end(),[](auto x){return x==std::numeric_limits<std::uint64_t>::max();}),
            "cold proof9 fixed study seed");
        const auto dir=std::filesystem::absolute(std::filesystem::path(argv[2]));
        t::require(std::filesystem::is_directory(dir.parent_path()) &&
            !std::filesystem::is_symlink(dir.parent_path()) && !std::filesystem::exists(dir) &&
            !std::filesystem::is_symlink(dir) && std::filesystem::create_directory(dir),"cold proof9 fresh scratch directory");
        auto backing=std::make_unique<r::e::cold::Owner>(dir/"rows.bin",r::e::cold_limits(model.role.storage_limits));
        SeededSchedule<count> schedule(profile,first,seed);
        with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
            Output out(model.output);out.magic("OPLR9E05");
            write_model(out,model,profile,first,f::input_cap);words(out,seed);
            std::uint64_t parent=1'044'096;
            write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);
            final_checkpoint(out,owner,catalog,history,chance,parent,count);
            out.magic("OPLR5S01");
            for(auto cells:{r::e::role_five_committed,r::e::role_five_resident,owner.storage_receipt().committed_cells,
                owner.storage_receipt().requested_peak_cells})
                words(out,std::array<std::uint64_t,3>{cells.regrets,cells.averages,cells.policies});
            parent+=resume::typed_receipt_work+schedule.receipt(out);
            const auto& b=owner.cold_receipt();const auto& m=owner.cold_metrics();
            const auto& f=model.role.storage.backing;
            out.magic("OPLCRB01");words(out,b.values());
            words(out,std::array<std::uint64_t,4>{m.peak_cached_records,m.peak_cached_present,m.peak_cache_bytes,m.codec_work});
            words(out,std::array<std::uint64_t,11>{f.work,f.metadata_bytes,f.numeric_bytes,f.file_bytes,
                f.lookup_calls,f.read_records,f.write_records,f.export_rows,f.export_calls,
                model.role.storage.codec_work,model.role.storage.backing_bytes});
            parent+=512;
            t::require(b.commits==count && b.staged==owner.storage_receipt().staged_rows &&
                b.lookups==owner.storage_receipt().reads && b.visible==owner.storage_receipt().current_rows &&
                b.export_rows==b.visible && b.exports==1 && b.work<=f.work && m.codec_work<=model.role.storage.codec_work &&
                owner.storage_receipt().work+owner.storage_receipt().quantizer_work+owner.receipt().own_work+b.work<=model.component,
                "cold proof9 actual complete composed ledger");
            owner.finish_cold();
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLR9F05");
        },std::move(backing));
        return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
