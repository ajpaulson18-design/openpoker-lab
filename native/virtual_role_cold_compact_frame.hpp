#pragma once
// Exact, self-delimiting physical frame for a canonical role cold record.
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <stdexcept>

namespace openpoker::virtual_role_cold_compact_frame {
inline constexpr std::size_t key_bytes=32, prefix=key_bytes+1, descriptor=40, cell_bytes=64;
inline constexpr std::size_t minimum=49, maximum=289, fixed=296;
inline constexpr std::uint64_t grid=std::uint64_t{1}<<52;
inline constexpr std::array<std::size_t,3> widths{48,8,8}, offsets{0,48,56};
using Record=std::array<unsigned char,fixed>;

inline void require(bool valid,const char* reason) {
    if(!valid)throw std::runtime_error(reason);
}
inline std::uint64_t share(std::size_t actions,std::size_t action) {
    return grid/actions+static_cast<std::uint64_t>(action<grid%actions);
}
inline std::uint64_t policy(const Record& row,std::size_t at) {
    std::uint64_t value=0;
    for(std::size_t i=0;i<8;++i)value|=std::uint64_t{row[at+i]}<<(8*i);
    return value;
}
inline unsigned flags_for(const Record& row,std::size_t actions) {
    unsigned flags=0;
    for(std::size_t i=0;i<actions;++i) {
        const auto at=descriptor+i*cell_bytes;
        if(!(flags&1U) && std::any_of(row.data()+at,row.data()+at+48,[](auto x){return x!=0;}))flags|=1U;
        if(!(flags&2U) && std::any_of(row.data()+at+48,row.data()+at+56,[](auto x){return x!=0;}))flags|=2U;
        if(!(flags&4U) && policy(row,at+56)!=share(actions,i))flags|=4U;
    }
    return flags;
}
inline std::size_t size(std::size_t actions,unsigned flags) {
    require(actions>=2 && actions<=4 && flags<8 && (flags&3U),"cold compact invalid frame tag");
    std::size_t per_action=0;
    for(std::size_t f=0;f<widths.size();++f)if(flags&(1U<<f))per_action+=widths[f];
    return prefix+actions*per_action;
}
inline std::size_t pack(Record& row,std::size_t actions) {
    require(actions>=2 && actions<=4,"cold compact invalid menu width");
    const auto flags=flags_for(row,actions);
    const auto extent=size(actions,flags);
    row[key_bytes]=static_cast<unsigned char>(actions | (flags<<3));
    std::size_t cursor=prefix;
    for(std::size_t i=0;i<actions;++i) {
        for(std::size_t f=0;f<widths.size();++f)if(flags&(1U<<f)) {
            const auto field=descriptor+i*cell_bytes+offsets[f];
            // Packed fields only move towards the front of the same record.
            std::memmove(row.data()+cursor,row.data()+field,widths[f]);
            cursor+=widths[f];
        }
    }
    require(cursor==extent,"cold compact packed extent");
    return extent;
}
inline void unpack(Record& row,std::size_t extent) {
    require(extent>=minimum && extent<=maximum,"cold compact invalid physical length");
    const auto tag=row[key_bytes];
    const std::size_t actions=tag&7U;
    const unsigned flags=tag>>3;
    require(extent==size(actions,flags),"cold compact frame disagrees with indexed length");
    auto cursor=extent;
    // Expanding in reverse keeps all as-yet unread packed fields intact.
    for(std::size_t i=actions;i>0;--i) {
        for(std::size_t f=widths.size();f>0;--f) {
            const auto field=descriptor+(i-1)*cell_bytes+offsets[f-1];
            const auto width=widths[f-1];
            if(flags&(1U<<(f-1))) {
                cursor-=width;
                std::memmove(row.data()+field,row.data()+cursor,width);
            } else if(f==3) {
                const auto units=share(actions,i-1);
                for(std::size_t b=0;b<width;++b)row[field+b]=static_cast<unsigned char>(units>>(8*b));
            } else std::fill_n(row.data()+field,width,std::uint8_t{});
        }
    }
    row[key_bytes]=static_cast<unsigned char>(actions);
    std::fill(row.data()+prefix,row.data()+descriptor,std::uint8_t{});
    std::fill(row.data()+descriptor+actions*cell_bytes,row.data()+fixed,std::uint8_t{});
    require(cursor==prefix && flags_for(row,actions)==flags,"cold compact noncanonical frame families");
}
static_assert(prefix+2*8==minimum && prefix+4*cell_bytes==maximum && maximum<fixed);
} // namespace openpoker::virtual_role_cold_compact_frame
