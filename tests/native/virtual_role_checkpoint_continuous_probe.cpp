#define OPENPOKER_ROLE_RESUME_ENTRY openpoker_preserved_checkpoint_resume_main
#include "virtual_role_checkpoint_resume_probe.cpp"

namespace {
inline constexpr auto epochs=r::e::role_continuous_epochs;
} // namespace

int main(int argc,char** argv) {
    try {
        t::require(argc==2,"one explicit bounded continuous four-epoch request");
        const auto model=resume::admit(r::PersistentCarrier::compact_continuous);
        Input input{std::filesystem::path(argv[1])};
        input.magic("OPLRTI01");
        const auto version=input.word(),profile=input.word(),requested=input.word(),first=input.word();
        t::require(version==1 && profile<2 && requested==epochs &&
            first<=std::numeric_limits<std::uint64_t>::max()-epochs,"continuous role lifetime, profile or absolute start");
        std::array<std::uint64_t,4> seed{};
        for (auto& word:seed) word=input.word();
        input.end();
        SeededSchedule<epochs> schedule(profile,first,seed);
        with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
            Output out(model.output);
            out.magic("OPLRTE01");
            write_model(out,model,profile,first,f::input_cap);
            words(out,seed);
            std::uint64_t parent=1'044'096;
            write_seeded_worlds(out,source,history,owner,model,schedule,parent,1);
            final_checkpoint(out,owner,catalog,history,chance,parent,epochs);
            parent+=schedule.receipt(out);
            publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLRTF01");
        });
        return 0;
    } catch (const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 2;
    }
}
