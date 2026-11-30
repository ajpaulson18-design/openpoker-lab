#define OPENPOKER_ROLE_RESUME_ENTRY openpoker_preserved_checkpoint_resume_main
#include "virtual_role_checkpoint_resume_probe.cpp"

namespace {
inline constexpr auto epochs=r::e::role_continuous_epochs;

struct ContinuousRequest {
    std::uint64_t profile, first;
    std::array<std::uint64_t,4> seed{};
};

ContinuousRequest read_continuous_request(const std::filesystem::path& path) {
    Input input(path);
    input.magic("OPLRTI01");
    const auto version=input.word(),profile=input.word(),requested=input.word(),first=input.word();
    t::require(version==1 && profile<2 && requested==epochs &&
        first<=std::numeric_limits<std::uint64_t>::max()-epochs,"continuous role lifetime, profile or absolute start");
    ContinuousRequest request{profile,first};
    for (auto& word:request.seed) word=input.word();
    input.end();
    return request;
}

template<class Export>
void train_continuous(const f::Forecast& model,const ContinuousRequest& request,Export&& export_image) {
    SeededSchedule<epochs> schedule(request.profile,request.first,request.seed);
    with_checkpoint_owners(model,request.profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
        Output out(model.output);
        out.magic("OPLRTE01");
        write_model(out,model,request.profile,request.first,f::input_cap);
        words(out,request.seed);
        std::uint64_t parent=1'044'096;
        write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);
        export_image(out,owner,catalog,history,chance,parent);
        parent+=schedule.receipt(out);
        publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLRTF01");
    });
}
} // namespace

#ifndef OPENPOKER_ROLE_CONTINUOUS_ENTRY
#define OPENPOKER_ROLE_CONTINUOUS_ENTRY main
#endif
int OPENPOKER_ROLE_CONTINUOUS_ENTRY(int argc,char** argv) {
    try {
        t::require(argc==2,"one explicit bounded continuous four-epoch request");
        const auto model=resume::admit(r::PersistentCarrier::compact_continuous);
        train_continuous(model,read_continuous_request(std::filesystem::path(argv[1])),
            [&](Output& out,auto& owner,auto& catalog,auto& history,auto& chance,std::uint64_t& parent) {
            final_checkpoint(out,owner,catalog,history,chance,parent,epochs);
        });
        return 0;
    } catch (const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 2;
    }
}
