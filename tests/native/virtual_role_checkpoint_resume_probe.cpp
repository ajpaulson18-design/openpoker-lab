#define OPENPOKER_ROLE_SEEDED
#define OPENPOKER_ROLE_FINAL_CHECKPOINT_ENTRY openpoker_preserved_final_checkpoint_main
#include "virtual_role_final_checkpoint_probe.cpp"
#include "../../native/virtual_role_checkpoint_resume.hpp"

namespace {
namespace resume = openpoker::virtual_role_checkpoint_resume;

resume::Digest expected_digest(std::string_view text) {
    t::require(text.size()==64,"role resume expected digest length");
    const auto nibble=[](char c) -> std::uint64_t {
        if (c>='0' && c<='9') return c-'0';
        if (c>='a' && c<='f') return 10+c-'a';
        throw std::invalid_argument("role resume expected digest lowercase hex");
    };
    resume::Digest words{};
    for (std::size_t i=0;i<32;++i)
        words[i/8]|=((nibble(text[2*i])<<4)|nibble(text[2*i+1]))<<(8*(i%8));
    return words;
}

std::vector<unsigned char> read_request(const std::filesystem::path& path) {
    t::require(std::filesystem::is_regular_file(path) && !std::filesystem::is_symlink(path) &&
        std::filesystem::file_size(path)<=resume::input_cap,"role resume bounded regular request file");
    std::ifstream stream(path,std::ios::binary);
    t::require(bool(stream),"role resume request unreadable");
    std::vector<unsigned char> bytes;
    bytes.reserve(resume::input_cap);
    char byte;
    while (stream.get(byte)) {
        t::require(bytes.size()<resume::input_cap,"role resume request grew beyond cap");
        bytes.push_back(static_cast<unsigned char>(byte));
    }
    t::require(stream.eof() && !stream.bad() && bytes.size()>=resume::input_header_bytes,
        "role resume request read or header length");
    return bytes;
}

void write_model(Output& out,const f::Forecast& model,std::uint64_t profile,std::uint64_t first,std::size_t request_cap) {
    const auto total=model.role_limits.continuous_epochs;
    words(out,std::array<std::uint64_t,20>{1,profile,first,first+total,model.work,model.entries,model.payload,model.output,
        request_cap,model.catalog.max_work,model.history,model.chance,model.component,model.parent,
        model.raw.work(),model.role.storage.restore_work,model.role_limits.rows,model.role_limits.slots,
        r::e::budgeted(model.role.storage_limits)?model.role.storage_limits.max_rows_touched:total*r::e::role_resume_stage_rows,
        r::e::budgeted(model.role.storage_limits)?model.role.storage_limits.max_slots_touched:total*r::e::role_resume_stage_slots});
}

template<std::size_t Epochs,class Template>
void write_seeded_worlds(Output& out,const Template& source,r::h::History& history,r::Store& owner,
        const f::Forecast& model,SeededSchedule<Epochs>& schedule,std::uint64_t& parent,unsigned first_record) {
    for (unsigned i=0;i<Epochs;++i) {
        const auto selectors=schedule.worlds[i].selectors;
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
        openpoker::virtual_role_phase_diagnostics::mark(openpoker::virtual_role_phase_diagnostics::Mark::world_begin);
#endif
        owner.apply_world(selectors[0],selectors[1],[&](r::Store::Epoch& epoch,const r::Certificate& sample) {
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            openpoker::virtual_role_phase_diagnostics::mark(openpoker::virtual_role_phase_diagnostics::Mark::callback_begin);
#endif
            auto tickets=schedule.tickets(i);
            w::BasicWalk<decltype(tickets)> walk(source,history,epoch,sample,std::move(tickets),model.raw);
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            openpoker::virtual_role_phase_diagnostics::mark(openpoker::virtual_role_phase_diagnostics::Mark::walk_begin);
#endif
            walk.run();
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            openpoker::virtual_role_phase_diagnostics::mark(openpoker::virtual_role_phase_diagnostics::Mark::stage_end);
#endif
            t::require(walk.rows().size()<=model.role_limits.rows && walk.slots()<=model.role_limits.slots &&
                walk.choices().size()<=resume::tickets_per_world,"four-epoch role world census");
            schedule.observe(i,walk.complete_ticket_source());
            raw_world(out,i+first_record,sample,walk);
            for (const auto work:walk.actual_work()) parent+=work;
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            openpoker::virtual_role_phase_diagnostics::mark(openpoker::virtual_role_phase_diagnostics::Mark::raw_end);
#endif
        });
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
        openpoker::virtual_role_phase_diagnostics::mark(openpoker::virtual_role_phase_diagnostics::Mark::world_end);
#endif
    }
}

void publish_four_epochs(Output& out,const f::Forecast& model,r::Store& owner,r::h::History& history,
        r::c::Catalog& catalog,p::PreparedPublicChance& chance,std::uint64_t parent,const char* footer) {
    const auto& saved=owner.storage_receipt();
    t::require(!owner.failed() && parent<=model.parent && history.receipt().work<=model.history &&
        catalog.receipt().work<=model.catalog.max_work && chance.receipt().modeled_work==model.chance &&
        saved.work+saved.quantizer_work+owner.receipt().own_work<=model.component,
        "four-epoch role complete actual owner ledgers");
    out.magic(footer);
    out.word(parent);
    out.word(out.size()+8);
    t::require(out.size()<=model.output,"four-epoch role complete output bound");
#ifdef _WIN32
    t::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"four-epoch role binary stdout mode");
#endif
    out.publish();
}

void continue_checkpoint(std::span<const unsigned char> request,const resume::Digest& digest,const f::Forecast& model) {
    const auto read=[&](std::size_t offset) {
        std::uint64_t value=0;
        for (std::size_t i=0;i<8;++i) value|=std::uint64_t{request[offset+i]}<<(8*i);
        return value;
    };
    constexpr std::string_view magic="OPLRRI01";
    t::require(std::equal(magic.begin(),magic.end(),request.begin()),"role resume request magic");
    const auto version=read(8),profile=read(16),first=read(24);
    const auto image=request.subspan(resume::input_header_bytes);
    t::require(version==1 && profile<2 && first<=std::numeric_limits<std::uint64_t>::max()-4 &&
        image.size()==read(32),"role resume version/profile/absolute lifetime or image extent");
    const std::array<std::uint64_t,4> seed{read(40),read(48),read(56),read(64)};
    SeededSchedule<2> schedule(profile,first+2,seed);
    with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
        owner.restore_checkpoint(image);
        Output out(model.output);
        out.magic("OPLRRE01");
        write_model(out,model,profile,first,resume::input_cap);
        words(out,digest);
        std::uint64_t parent=1'044'096+resume::digest_work(request.size());
        write_seeded_worlds(out,source,history,owner,model,schedule,parent,3);
        final_checkpoint(out,owner,catalog,history,chance,parent);
        const auto& saved=owner.storage_receipt();
        out.magic("OPLRRS01");
        words(out,std::array<std::uint64_t,3>{saved.restored_rows,saved.restored_slots,saved.restore_work});
        parent+=schedule.receipt(out);
        publish_four_epochs(out,model,owner,history,catalog,chance,parent,"OPLRRF01");
    });
}
} // namespace

#ifndef OPENPOKER_ROLE_RESUME_ENTRY
#define OPENPOKER_ROLE_RESUME_ENTRY main
#endif
int OPENPOKER_ROLE_RESUME_ENTRY(int argc,char** argv) {
    try {
        t::require(argc==3,"role resume requires a bounded request file and its trusted expected digest");
        const auto model=resume::admit();
        const auto expected=expected_digest(argv[2]);
        const auto request=read_request(argv[1]);
        const auto digest=resume::digest(request);
        t::require(digest==expected,"role resume request does not match the trusted digest");
        continue_checkpoint(request,digest,model);
        return 0;
    } catch (const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 2;
    }
}
