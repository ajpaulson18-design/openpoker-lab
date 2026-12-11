// Private read-only admission of a compact final state for future restoration.
#define main openpoker_preserved_role_walk_probe_main
#include "virtual_opponent_role_walk_probe.cpp"
#undef main
#include "../../native/virtual_role_checkpoint_image.hpp"

namespace image=openpoker::virtual_role_checkpoint_image;

namespace {
std::vector<unsigned char> read_image(const std::filesystem::path& path) {
    image::require(std::filesystem::is_regular_file(path) && !std::filesystem::is_symlink(path),
                   "checkpoint verifier regular input file");
    const auto size=std::filesystem::file_size(path);
    image::require(size>=image::header_bytes && size<=image::image_cap,"checkpoint verifier input byte ceiling");
    std::vector<unsigned char> raw(static_cast<std::size_t>(size));
    std::ifstream input(path,std::ios::binary);
    image::require(bool(input),"checkpoint verifier file open");
    input.read(reinterpret_cast<char*>(raw.data()),static_cast<std::streamsize>(raw.size()));
    image::require(input.gcount()==static_cast<std::streamsize>(raw.size()) &&
                   input.peek()==std::char_traits<char>::eof() && !input.bad(),
                   "checkpoint verifier input extent changed");
    return raw;
}
}

int main(int argc,char** argv) {
    try {
        image::require(argc==2,"one explicit compact checkpoint image required");
        const auto raw=read_image(std::filesystem::path(argv[1]));
        // Authenticate framing and geometry before constructing any owners.
        image::Reader prefix(raw);
        prefix.magic();
        const auto commits=prefix.word(), rows=prefix.word(), slots=prefix.word();
        image::require(commits==2 && rows && rows<=image::max_rows && 2*rows<=slots &&
                       slots<=4*rows && slots<=image::max_slots && prefix.word()==365 && prefix.word()==52 &&
                       prefix.word()==t::grid && raw.size()==image::header_bytes+image::row_bytes*rows+image::slot_bytes*slots,
                       "checkpoint verifier closed image preflight");
        t::betting::Template source(t::configuration(),t::template_limits());
        f::g::Geometry geometry;
        f::g::census(source,source.root(),{},geometry);
        f::validate_source(source,geometry);
        const auto deck=p::DeckDefinition::full52();
        r::h::Limits limits;
        limits.nodes=1105;
        limits.entries=32*1105+1;
        limits.depth=15;
        limits.owned_bytes=t::history_bytes;
        limits.work=image::history_work;
        r::h::History history(source,deck,limits);
        r::c::Catalog catalog(history,{1326,1326},image::catalog_limits());
        image::policy::Quantizer quantizer(image::policy_limits());
        Output out;
        out.magic("OPLRVI01");
        words(out,std::array<std::uint64_t,7>{1,rows,slots,image::image_cap,image::image_decode_work,
              image::history_work,image::quantizer_row_work*image::max_rows});
        const auto result=image::validate(history,catalog,quantizer,raw,[&](
                const r::c::RowId&,const image::Row& row,std::array<std::uint8_t,2> hole,
                const r::h::History::DecisionPath& order,std::size_t depth) {
            words(out,std::array<std::uint64_t,8>{row.actor,row.holding,row.ordinal,row.source,row.actions,hole[0],hole[1],depth});
            words(out,order);
            for(std::size_t a=0;a<row.actions;++a) {
                out.integer(row.regrets[a],6,true);
                out.word(row.averages[a]);
                out.word(row.units[a]);
            }
        });
        const auto& h=history.receipt();
        const auto& c=catalog.receipt();
        const auto& q=quantizer.receipt();
        out.magic("OPLRVF01");
        words(out,std::array<std::uint64_t,11>{result.rows,result.slots,result.average_mass,result.work,h.work,
              c.work,c.lookups,c.public_blocks,c.menus,q.work,q.rows});
        const auto expected=64+200*rows+64*slots+96;
        image::require(out.size()==expected && expected<=f::output_upper,"checkpoint complete validation response extent");
#ifdef _WIN32
        image::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"checkpoint verifier binary stdout");
#endif
        out.publish();
        return 0;
    } catch(const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 2;
    }
}
