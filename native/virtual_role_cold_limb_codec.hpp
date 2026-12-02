#pragma once
// Exact signed two's-complement 384-bit wire <-> sign-magnitude integer.
// All six words are explicit; neither floating point nor narrowing arithmetic
// is involved. Boost's fixed-size chunk interface imports/exports magnitude.
#include "dyadic_policy.hpp"
#include "virtual_role_cold_rows.hpp"
#include <array>
#include <bit>
#include <cstdint>
#include <stdexcept>
#include <limits>
#include <type_traits>

namespace openpoker::virtual_role_cold_limb_codec {
namespace cold=virtual_role_cold_rows;
using Integer=dyadic_policy::Integer;
using Words=std::array<std::uint64_t,6>;

inline void complement(Words& words) noexcept {
    std::uint64_t carry=1;
    for(auto& w:words) {
        w=~w;
        const auto before=w;
        w+=carry;
        carry=static_cast<std::uint64_t>(carry && w<before);
    }
}
inline std::size_t magnitude_bits(const Integer& value) {
    const auto& b=value.backend();
    using Limb=std::remove_cvref_t<decltype(b.limbs()[0])>;
    return b.size()?std::numeric_limits<Limb>::digits*(b.size()-1)+std::bit_width(b.limbs()[b.size()-1]):0;
}
inline Integer decode(const cold::Record& r,std::size_t at) {
    Words words{};
    std::uint64_t any=0;
    for(std::size_t i=0;i<words.size();++i){words[i]=cold::word(r,at+8*i);any|=words[i];}
    if(!any)return Integer(0);
    const bool negative=(words.back()>>63)!=0;
    if(negative)complement(words);
    Integer value;
    boost::multiprecision::import_bits(value,words.data(),words.data()+words.size(),64,false);
    if(negative)value.backend().negate();
    return value;
}
inline void encode(cold::Record& r,std::size_t at,const Integer& value) {
    if(magnitude_bits(value)>375)throw std::runtime_error("cold limb regret codec signed width");
    Words words{};
    // export_bits writes the absolute magnitude (the sign is stored
    // separately by the existing integer backend). The prechecked width
    // guarantees at most six 64-bit chunks including the zero case.
    const auto end=boost::multiprecision::export_bits(value,words.data(),64,false);
    if(end<=words.data() || end>words.data()+words.size())
        throw std::runtime_error("cold limb regret codec extent");
    if(value<0)complement(words);
    for(std::size_t i=0;i<words.size();++i)cold::put(r,at+8*i,words[i]);
}
}
