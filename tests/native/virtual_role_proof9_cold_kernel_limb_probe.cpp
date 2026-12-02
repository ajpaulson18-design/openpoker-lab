#define OPENPOKER_ROLE_COLD_KERNEL_PROFILE
#define OPENPOKER_ROLE_COLD_LIMB_KERNEL
#define OPENPOKER_ROLE_COLD_TRAINING_ENTRY openpoker_cold_limb_training
#include "virtual_role_proof9_cold_training_probe.cpp"
#include <fstream>

namespace {
// Independent Python supplies raw records, including invalid shapes, both
// signed-width extremes, carry chains and malformed partition/zero padding.
int limb_controls(const std::filesystem::path& path) {
    namespace c=openpoker::virtual_role_cold_rows;
    namespace k=openpoker::virtual_role_cold_limb_codec;
    std::ifstream in(path,std::ios::binary|std::ios::ate);
    c::require(bool(in),"cold limb controls explicit input");
    const auto size=in.tellg();
    c::require(size>=16 && size<=1024*1024,"cold limb controls bounded bytes");
    in.seekg(0);
    std::vector<unsigned char> bytes(static_cast<std::size_t>(size));
    c::require(bool(in.read(reinterpret_cast<char*>(bytes.data()),static_cast<std::streamsize>(bytes.size()))),
        "cold limb controls complete input");
    c::require(std::equal(bytes.begin(),bytes.begin()+8,"OPLRLC01"),"cold limb controls request magic");
    std::size_t at=8;
    const auto word=[&]() {
        c::require(bytes.size()-at>=8,"cold limb controls word extent");
        std::uint64_t w=0;for(std::size_t i=0;i<8;++i)w|=std::uint64_t{bytes[at+i]}<<(8*i);
        at+=8;return w;
    };
    const auto n=word();
    c::require(n>0 && n<=1024 && bytes.size()==16+n*(48+c::record_bytes),"cold limb controls exact case extent");
    for(std::size_t j=0;j<n;++j) {
        const auto age=word();
        const c::Shape s{word(),word(),word(),word(),word()};
        c::Record raw{};
        std::copy_n(bytes.begin()+static_cast<std::ptrdiff_t>(at),raw.size(),raw.begin());at+=raw.size();
        bool accepted=true;
        try{c::validate_record(raw,s,age);}catch(const std::runtime_error&){accepted=false;}
        std::cout<<j<<' '<<accepted<<'\n';
        for(std::size_t a=0;a<4;++a) {
            const auto offset=c::descriptor_bytes+a*c::action_bytes;
            const auto decoded=k::decode(raw,offset);
            c::Record output{};
            bool encoded=true;
            try{k::encode(output,offset,decoded);}catch(const std::runtime_error&){encoded=false;}
            const bool same=std::equal(raw.begin()+static_cast<std::ptrdiff_t>(offset),
                raw.begin()+static_cast<std::ptrdiff_t>(offset+48),
                output.begin()+static_cast<std::ptrdiff_t>(offset));
            std::cout<<decoded.str()<<' '<<encoded<<' '<<(encoded&&same)<<'\n';
        }
    }
    c::require(at==bytes.size(),"cold limb controls complete case census");
    return 0;
}
}
int main(int argc,char** argv) {
    if(argc==3 && std::string_view(argv[1])=="--limb-controls") {
        try{return limb_controls(std::filesystem::path(argv[2]));}
        catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
    }
    return openpoker_cold_limb_training(argc,argv);
}
