#pragma once

#include "virtual_sparse_strategy_epoch.hpp"
#include <boost/multiprecision/cpp_int/import_export.hpp>
#include <string_view>

namespace openpoker::virtual_role_checkpoint_image {
namespace state = virtual_sparse_strategy_epoch;
namespace catalog = virtual_strategy_catalog;
namespace history = virtual_dyadic_history;
namespace policy = dyadic_policy;

inline constexpr std::size_t max_rows = 408, max_slots = 1632, max_actions = 4;
inline constexpr std::size_t header_bytes = 56, row_bytes = 40, slot_bytes = 64;
inline constexpr std::size_t image_cap = header_bytes + row_bytes*max_rows + slot_bytes*max_slots;
inline constexpr std::uint64_t history_row_work = 1800;
inline constexpr std::uint64_t quantizer_row_work = 12000;
inline constexpr std::uint64_t image_decode_work = 1024 + 8*image_cap + 256*max_rows + 512*max_slots;
inline constexpr std::uint64_t history_setup_work = 1280 + 4096*1105;
inline constexpr std::uint64_t history_work = history_setup_work + max_rows*history_row_work;
static_assert(image_cap == 120824 && history_work <= 42000000);

inline void require(bool condition,const char* message) {
    if(!condition) throw std::runtime_error(message);
}

class Reader final {
    std::span<const unsigned char> bytes_;
    std::size_t used_ = 0;
public:
    explicit Reader(std::span<const unsigned char> bytes) : bytes_(bytes) {
        require(bytes_.size()>=header_bytes && bytes_.size()<=image_cap,"checkpoint image bounded length");
    }
    void magic() {
        constexpr std::string_view signature="OPLRCP01";
        for(const char c:signature)
            require(bytes_[used_++]==static_cast<unsigned char>(c),"checkpoint image version");
    }
    [[nodiscard]] std::uint64_t word() {
        require(bytes_.size()-used_>=8,"checkpoint image truncated word");
        std::uint64_t result=0;
        for(std::size_t i=0;i<8;++i) result|=std::uint64_t{bytes_[used_++]}<<(8*i);
        return result;
    }
    [[nodiscard]] state::Integer regret() {
        std::array<std::uint64_t,6> limbs{};
        for(auto& limb:limbs) limb=word();
        const bool negative=(limbs.back()>>63)!=0;
        if(negative) {
            std::uint64_t carry=1;
            for(auto& limb:limbs) {
                limb=~limb+carry;
                carry=static_cast<std::uint64_t>(carry && limb==0);
            }
        }
        state::Integer value;
        boost::multiprecision::import_bits(value,limbs.begin(),limbs.end(),64,false);
        return negative ? -value : value;
    }
    void end() const {require(used_==bytes_.size(),"checkpoint image trailing data");}
};

inline std::array<std::uint8_t,2> full52_hole(std::uint64_t index) {
    require(index<1326,"checkpoint original holding index domain");
    for(unsigned first=0;first<51;++first) {
        const auto count=51-first;
        if(index<count) return {static_cast<std::uint8_t>(first),static_cast<std::uint8_t>(first+1+index)};
        index-=count;
    }
    throw std::logic_error("checkpoint complete holding decode");
}

struct Row {
    std::uint64_t actor, holding, ordinal, source, actions;
    std::array<state::Integer,max_actions> regrets{};
    std::array<std::uint64_t,max_actions> averages{}, units{};
};

struct Receipt {
    std::uint64_t rows=0, slots=0, average_mass=0, work=0;
};

inline catalog::Limits catalog_limits() {
    catalog::Limits limits;
    limits.max_public_blocks=max_rows;
    limits.max_information_rows_seen=max_rows;
    limits.max_action_slots_seen=max_slots;
    limits.max_menus=max_rows;
    limits.max_holding_count=1326;
    limits.max_lookups=2*max_rows;
    limits.max_work=catalog::Catalog::work_forecast(limits);
    limits.max_metadata_entries=catalog::Catalog::metadata_word_forecast(limits);
    limits.max_metadata_payload_bits=64*limits.max_metadata_entries;
    return limits;
}

inline policy::Limits policy_limits() {
    policy::Limits limits;
    limits.work=quantizer_row_work*max_rows;
    limits.integer_bits=704;
    limits.entries=512;
    limits.integer_payload_bits=1<<20;
    return limits;
}

// The caller owns a private reconstruction Catalog and Quantizer. This
// verifier passes each checked row into private staging. Its successful
// terminal receipt must precede any exposure of staged values or RowIds.
template<class Visitor>
Receipt validate(history::History& histories,catalog::Catalog& catalog_owner,policy::Quantizer& quantizer,
                 std::span<const unsigned char> image,Visitor&& visitor) {
    require(catalog_owner.owns_identity(histories,{1326,1326}) &&
            histories.supports_deck(full_deck_public_chance::DeckDefinition::full52()) &&
            histories.receipt().nodes==1105 && histories.receipt().max_depth<=15 &&
            catalog_owner.receipt().information_rows_seen==0 && quantizer.receipt().rows==0,
            "checkpoint image private fresh owner and full52 game");
    Reader reader(image);
    reader.magic();
    const auto commits=reader.word(), rows=reader.word(), slots=reader.word();
    const auto dr=reader.word(), da=reader.word(), grid=reader.word();
    require(commits==2 && rows && rows<=max_rows && 2*rows<=slots && slots<=4*rows && slots<=max_slots &&
            dr==365 && da==52 && grid==policy::grid_units && image.size()==header_bytes+row_bytes*rows+slot_bytes*slots,
            "checkpoint image header, carriers and complete byte extent");
    Receipt receipt;
    receipt.work=1024+8*image.size()+256*rows+512*slots;
    require(receipt.work<=image_decode_work,"checkpoint image preflight work");
    const state::Integer regret_ceiling=state::Integer(1)<<370;
    // Catalog's distinct row census doubles as a duplicate detector.
    for(std::size_t index=0;index<rows;++index) {
        Row row{reader.word(),reader.word(),reader.word(),reader.word(),reader.word()};
        require(row.actor<2 && row.holding<1326 && row.source<388 &&
                row.actions>=2 && row.actions<=max_actions && row.actions<=slots-receipt.slots,
                "checkpoint row actor, hand, menu or slot domain");
        const auto k=static_cast<std::size_t>(row.actions);
        std::uint64_t mass=0, unit_sum=0;
        bool nonzero_regret=false;
        for(std::size_t a=0;a<k;++a) {
            row.regrets[a]=reader.regret();
            row.averages[a]=reader.word();
            row.units[a]=reader.word();
            require(row.regrets[a]>=-regret_ceiling && row.regrets[a]<=regret_ceiling &&
                    row.averages[a]<=2*grid-mass && row.units[a]<=grid-unit_sum,
                    "checkpoint signed regret, average or policy bound");
            mass+=row.averages[a];
            unit_sum+=row.units[a];
            nonzero_regret=nonzero_regret || row.regrets[a]!=0;
        }
        require((mass==0 || mass==grid || mass==2*grid) && (nonzero_regret || mass!=0) && unit_sum==grid,
                "checkpoint average mass, sparse row or policy partition");
        const auto cursor=histories.replay_decision_cursor(row.ordinal);
        history::History::DecisionPath order{};
        const auto key=histories.decision_key(cursor,&order);
        require(key.ordinal==row.ordinal && key.actor==row.actor && key.source==row.source && key.actions==k,
                "checkpoint restored full-history actor, source or menu differs");
        const auto hole=full52_hole(row.holding);
        const auto board=histories.visible_board(cursor);
        const auto visible=std::span(board).first(histories.visible_size(cursor));
        require(std::none_of(visible.begin(),visible.end(),[&](auto card){return card==hole[0] || card==hole[1];}),
                "checkpoint original holding blocks a visible card");
        const auto recomputed=quantizer.regret_policy(std::span(row.regrets).first(k));
        require(recomputed.size()==k && std::equal(recomputed.units().begin(),recomputed.units().end(),row.units.begin()),
                "checkpoint serialized policy disagrees with exact regret matching");
        std::array<std::string_view,max_actions> menu{};
        histories.decision_actions(cursor,std::span(menu).first(k));
        const auto id=catalog_owner.resolve(histories,cursor,static_cast<std::size_t>(row.actor),
            static_cast<std::size_t>(row.holding),1326,static_cast<std::size_t>(row.source),std::span(menu).first(k));
        require(catalog_owner.receipt().information_rows_seen==index+1,"checkpoint duplicate full information row");
        const auto restored=catalog_owner.view(id);
        require(restored.public_ordinal==row.ordinal && restored.actor==row.actor && restored.source_menu_ref==row.source &&
                restored.holding_index==row.holding && restored.actions.size()==k &&
                std::equal(restored.actions.begin(),restored.actions.end(),menu.begin()),
                "checkpoint fresh Catalog identity and action order");
        ++receipt.rows;
        receipt.slots+=k;
        receipt.average_mass+=mass/grid;
        visitor(id,row,hole,order,key.depth);
    }
    reader.end();
    require(receipt.rows==rows && receipt.slots==slots && quantizer.receipt().rows==rows &&
            catalog_owner.receipt().action_slots_seen==slots && histories.receipt().work<=history_work &&
            quantizer.receipt().work<=rows*quantizer_row_work,
            "checkpoint complete rows, slots and actual owner work");
    return receipt;
}
} // namespace openpoker::virtual_role_checkpoint_image
