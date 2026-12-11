#define OPENPOKER_ROLE_COLD_STORE_BACKING
#define OPENPOKER_ROLE_FIVE_WORLD_ENTRY openpoker_preserved_direct_main
#include "virtual_role_proof9_direct_stage_probe.cpp"

#ifndef OPENPOKER_ROLE_COLD_TRAINING_ENTRY
#define OPENPOKER_ROLE_COLD_TRAINING_ENTRY main
#endif
int OPENPOKER_ROLE_COLD_TRAINING_ENTRY(int argc,char** argv) {
    try {
        constexpr auto count=r::e::role_five_epochs;
        int request_arg=1,scratch_arg=2;
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
        namespace phase=openpoker::virtual_role_cold_profile;
        const bool profiled=argc==4 && std::string_view(argv[1])=="--profile-cold";
        const bool timed=argc==4 && (profiled || std::string_view(argv[1])=="--timed");
        if(timed){request_arg=2;scratch_arg=3;}
        t::require(argc==3 || timed,"explicit proof9 cold training request and fresh scratch directory required");
#else
        t::require(argc==3,"explicit proof9 cold training request and fresh scratch directory required");
#endif
        const auto model=resume::admit(r::PersistentCarrier::compact_continuous,true,true,count,true,true,true,true,true);
        Input input{std::filesystem::path(argv[request_arg])};
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
        input.magic("OPLR9I06");
#else
        input.magic("OPLR9I05");
#endif
        const auto version=input.word(),profile=input.word(),requested=input.word(),first=input.word();
        t::require(version==1 && profile==2 && requested==count && first==0,"cold proof9 bounded lifetime and start");
        std::array<std::uint64_t,4> seed{},ascending{};
        for(auto& word:seed)word=input.word();
        input.end();
        for(std::size_t i=0;i<32;++i)ascending[i/8]|=static_cast<std::uint64_t>(i)<<(8*(i%8));
        t::require(seed==std::array<std::uint64_t,4>{} || seed==ascending ||
            std::all_of(seed.begin(),seed.end(),[](auto x){return x==std::numeric_limits<std::uint64_t>::max();}),
            "cold proof9 fixed study seed");
        const auto dir=std::filesystem::absolute(std::filesystem::path(argv[scratch_arg]));
        t::require(std::filesystem::is_directory(dir.parent_path()) &&
            !std::filesystem::is_symlink(dir.parent_path()) && !std::filesystem::exists(dir) &&
            !std::filesystem::is_symlink(dir) && std::filesystem::create_directory(dir),"cold proof9 fresh scratch directory");
        auto backing=std::make_unique<r::e::cold::Owner>(dir/"rows.bin",r::e::cold_limits(model.role.storage_limits));
        SeededSchedule<count> schedule(profile,first,seed);
        with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
            Output out(model.output);
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            out.magic("OPLR9E06");
#else
            out.magic("OPLR9E05");
#endif
            write_model(out,model,profile,first,f::input_cap);words(out,seed);
            std::uint64_t parent=1'044'096;
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
            phase::Recorder recorder;
            const auto begin=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
            {
                phase::Scope scope(profiled?&recorder:nullptr);
#endif
                write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
            }
            const auto after_walk=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
#endif
            final_checkpoint(out,owner,catalog,history,chance,parent,count);
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
            const auto after_export=timed?std::chrono::steady_clock::now():std::chrono::steady_clock::time_point{};
#endif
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
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            const auto& append=owner.append_receipt();
            out.magic("OPLCRA01");words(out,append.values());parent+=256;
            t::require(append.read_seeks==b.reads && append.write_seeks<=b.commits &&
                append.committed_extent==b.file_extent && b.file_extent==b.write_bytes &&
                append.live_bytes==b.visible*r::e::cold::record_bytes,
                "cold append actual seek and published extent ledger");
#endif
            t::require(b.commits==count && b.staged==owner.storage_receipt().staged_rows &&
                b.lookups==owner.storage_receipt().reads && b.visible==owner.storage_receipt().current_rows &&
                b.export_rows==b.visible && b.exports==1 && b.work<=f.work && m.codec_work<=model.role.storage.codec_work &&
                owner.storage_receipt().work+owner.storage_receipt().quantizer_work+owner.receipt().own_work+b.work<=model.component,
                "cold proof9 actual complete composed ledger");
            owner.finish_cold();
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLR9F06");
#else
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLR9F05");
#endif
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
            if(timed) {
                const auto walk_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(after_walk-begin).count();
                const auto export_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(after_export-after_walk).count();
                t::require(walk_ns>0 && export_ns>0,"cold kernel timing clock");
                std::cerr<<"ROLE_COLD_WALK_NS "<<walk_ns<<" ROLE_COLD_EXPORT_NS "<<export_ns<<'\n';
                if(profiled) {
                    std::cerr<<"ROLE_COLD_PHASES";
                    for(std::size_t i=0;i<phase::count;++i)
                        std::cerr<<' '<<recorder.calls[i]<<' '<<recorder.nanoseconds[i];
                    std::cerr<<'\n';
                }
            }
#endif
        },std::move(backing));
        return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
