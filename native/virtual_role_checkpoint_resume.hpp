#pragma once

#include "virtual_opponent_role_walk_forecast.hpp"
#include "virtual_role_checkpoint_image.hpp"
#include "virtual_role_seeded_tickets.hpp"
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
#include "virtual_role_durable_snapshot.hpp"
#endif

namespace openpoker::virtual_opponent_role_epoch {
inline void Store::restore_checkpoint(std::span<const unsigned char> image) {
    try {
        healthy();
        require(!active_ && !visiting_ && limits_.persistent==PersistentCarrier::compact_resume,
                "role checkpoint restore requires the continuation carrier");
        storage_.restore_role_checkpoint(image);
    } catch (...) {
        failed_=true;
        throw;
    }
}
} // namespace openpoker::virtual_opponent_role_epoch

namespace openpoker::virtual_role_checkpoint_resume {
namespace forecast = virtual_opponent_role_walk_forecast;
namespace checkpoint = virtual_role_checkpoint_image;
namespace state = virtual_sparse_strategy_epoch;
namespace role = virtual_opponent_role_epoch;
namespace ticket = role_ticket_stream;
namespace seeded = virtual_role_seeded_tickets;
namespace training = virtual_dyadic_training;

inline constexpr std::size_t rows=2*state::role_resume_rows, slots=2*state::role_resume_slots;
inline constexpr std::size_t menus=388;
inline constexpr std::size_t tickets_per_world=129;
inline constexpr std::size_t input_header_bytes=72;
inline constexpr std::size_t input_cap=input_header_bytes+checkpoint::header_bytes+
    checkpoint::row_bytes*state::role_resume_rows+checkpoint::slot_bytes*state::role_resume_slots;
inline constexpr std::size_t world_upper=
    432+48*state::role_resume_stage_rows+72*state::role_resume_stage_slots+64*tickets_per_world+32;
inline constexpr std::size_t final_image_upper=checkpoint::header_bytes+checkpoint::row_bytes*rows+checkpoint::slot_bytes*slots;
inline constexpr std::size_t output_upper=200+2*world_upper+final_image_upper+296+32+88+24;
inline constexpr std::size_t continuous_output_upper=200+state::role_continuous_epochs*world_upper+final_image_upper+296+152+24;
inline constexpr std::size_t five_rows=state::role_five_epochs*state::role_resume_stage_rows;
inline constexpr std::size_t five_slots=state::role_five_epochs*state::role_resume_stage_slots;
inline constexpr std::uint64_t typed_receipt_work=256;
inline constexpr std::size_t five_output_upper=200+state::role_five_epochs*world_upper+
    checkpoint::header_bytes+checkpoint::row_bytes*five_rows+checkpoint::slot_bytes*five_slots+296+104+184+24;
static_assert(input_cap==86256 && output_upper==288504 && output_upper<=forecast::output_upper);
static_assert(continuous_output_upper==404088 && continuous_output_upper<=forecast::output_upper);
static_assert(five_output_upper==505064 && five_output_upper<=forecast::output_upper);

// BLAKE2b-256 over the bounded request, including the checkpoint's identity.
// The expected digest is supplied separately by the caller that verified it.
using Digest=std::array<std::uint64_t,4>;
inline constexpr std::uint64_t digest_work(std::size_t size) {
    return 1024+8*size+2048*((size+127)/128);
}
inline Digest digest(std::span<const unsigned char> bytes) {
    training::require(!bytes.empty() && bytes.size()<=input_cap,"role resume digest byte cap");
    auto hash=ticket::detail::iv;
    hash[0]^=0x01010020; // Digest bytes 32, key bytes 0, fanout 1, depth 1.
    std::size_t offset=0;
    while (offset<bytes.size()) {
        ticket::Block block{};
        const auto count=std::min<std::size_t>(128,bytes.size()-offset);
        for (std::size_t i=0;i<count;++i)
            block[i/8]|=std::uint64_t{bytes[offset+i]}<<(8*(i%8));
        offset+=count;
        ticket::detail::compress(hash,block,offset,offset==bytes.size());
    }
    return {hash[0],hash[1],hash[2],hash[3]};
}

inline forecast::Forecast admit(role::PersistentCarrier carrier=role::PersistentCarrier::compact_resume,
                               bool omit_zero_families=false,bool omit_uniform_policies=false,
                               std::size_t continuous_epochs=state::role_continuous_epochs,
                               bool proof9_quality=false,bool proof9_scheduled=false,bool proof9_leased_catalog=false,bool proof9_direct_stage=false
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
                               ,bool proof9_cold_backing=false
#endif
                               ) {
    const bool continuous=carrier==role::PersistentCarrier::compact_continuous;
    training::require(continuous || carrier==role::PersistentCarrier::compact_resume,"fixed four-epoch role carrier");
    auto model=forecast::domain(role::PersistentCarrier::compact,true);
    const bool five=continuous && continuous_epochs==state::role_five_epochs;
    const auto requested_rows=five?five_rows:rows;
    const auto requested_slots=five?five_slots:slots;
    const auto former_catalog=model.catalog;
    const auto former_role=model.role;
    model.role_limits.persistent=carrier;
    model.role_limits.omit_zero_families=omit_zero_families;
    model.role_limits.omit_uniform_policies=omit_uniform_policies;
    model.role_limits.continuous_epochs=continuous_epochs;
    model.role_limits.proof9_quality=proof9_quality;
    model.role_limits.proof9_scheduled=proof9_scheduled;
    model.role_limits.proof9_leased_catalog=proof9_leased_catalog;
    model.role_limits.proof9_direct_stage=proof9_direct_stage;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    model.role_limits.proof9_cold_backing=proof9_cold_backing;
#endif
    model.role_limits.holding_count=proof9_quality?2:1326;
    model.role_limits.rows=state::role_resume_stage_rows;
    model.role_limits.slots=state::role_resume_stage_slots;
    model.role_limits.catalog_blocks=requested_rows;
    model.role=role::forecast(model.role_limits);
    const auto& store=model.role.storage_limits;
    const auto epochs=store.max_epochs;
    auto& catalog=model.catalog;
    catalog.max_public_blocks=requested_rows;
    catalog.max_information_rows_seen=requested_rows;
    catalog.max_action_slots_seen=requested_slots;
    catalog.max_menus=menus;
    catalog.max_holding_count=model.role_limits.holding_count;
    catalog.max_lookups=2*store.max_restored_rows+
        (proof9_leased_catalog?1:3)*epochs*model.role_limits.rows+requested_rows;
    if (proof9_leased_catalog) {catalog.max_menu_actions=state::action_limit;catalog.combined_views=true;}
    catalog.max_work=role::c::Catalog::work_forecast(catalog);
    catalog.max_metadata_entries=role::c::Catalog::metadata_word_forecast(catalog);
    catalog.max_metadata_payload_bits=64*catalog.max_metadata_entries;
    model.history=model.history-former_role.storage.history_read_work+model.role.storage.history_read_work+
        (epochs-2)*forecast::history_per_world+model.role.extra_history_work-former_role.extra_history_work;
    using Prepared=training::prepared::PreparedPublicChance;
    const auto holdings=model.role_limits.holding_count;
    model.chance=Prepared::weighted_joint_setup_work_bound(holdings,holdings)+
        epochs*Prepared::weighted_joint_ticket_work_bound(holdings,holdings);
    model.component=model.role.storage.component_work+model.role.own_work;
    model.parent=1'044'096+epochs*model.raw.work()+512+128*requested_rows+64*requested_slots+seeded::work_bound(epochs)+
        (continuous?0:digest_work(input_cap))+(five?typed_receipt_work:0);
    // The request buffer and typed decoder temporaries live alongside the
    // training owners. The output buffer uses the tighter continuation bound.
    const auto decode_scratch_entries=continuous?0:1024;
    const auto request_bytes=continuous?forecast::input_cap:input_cap;
    auto reserved_output=continuous?(five?five_output_upper:continuous_output_upper):output_upper;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    if(proof9_cold_backing){
        reserved_output+=272;model.parent+=512;
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
        reserved_output+=40;model.parent+=256;
#endif
    }
#endif
    model.entries=model.entries-former_catalog.max_metadata_entries-former_role.entries-forecast::input_cap-model.output+
        catalog.max_metadata_entries+model.role.entries+request_bytes+decode_scratch_entries+reserved_output;
    model.payload=model.payload-former_catalog.max_metadata_payload_bits-former_role.payload_bits-64*forecast::input_cap-8*model.output+
        catalog.max_metadata_payload_bits+model.role.payload_bits+64*(request_bytes+decode_scratch_entries)+8*reserved_output;
    model.output=reserved_output;
    model.work=training::template_cap+catalog.max_work+model.history+model.chance+model.component+
        model.parent+16*(model.output+request_bytes);
    training::require(catalog.max_work<=42'000'000 && model.history<=training::history_cap &&
        model.chance<=training::chance_cap && model.component<=training::state_cap &&
        model.parent<=training::parent_cap && model.work<=training::work_cap &&
        model.entries<=training::entries_cap && model.payload<=training::payload_cap,
        "role checkpoint continuation exceeds unchanged caps");
    return model;
}
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
struct Budget32 {
    std::size_t row_visits=state::role_budget_rows,slot_visits=state::role_budget_slots,
        encounters=state::role_budget_encounters,quantized=state::role_budget_quantized;
};
inline constexpr std::size_t budget32_spool_bytes=12288,budget32_receipt_bytes=104;
inline constexpr std::uint64_t budget32_receipt_work=256;
inline constexpr std::size_t budget32_output_upper(Budget32 quota={}) {
    constexpr auto t=state::role_budget_epochs;
    // Each charged row, slot, and ticket appears once in the raw transcript.
    // The latest full-key image cannot exceed the same cumulative row/slot quota.
    auto tickets=tickets_per_world*t;
#ifdef OPENPOKER_ROLE_PROOF11_T56
    // Each recorded ticket belongs to one charged opponent decision.
    // The encounter reservation therefore bounds cumulative choice bytes.
    tickets=std::min(tickets,quota.encounters);
#endif
    return 200+t*(432+32)+48*quota.row_visits+72*quota.slot_visits+64*tickets+
        checkpoint::header_bytes+checkpoint::row_bytes*quota.row_visits+
        checkpoint::slot_bytes*quota.slot_visits+296+104+(8+t*4*8+16)+272+40+budget32_receipt_bytes+24;
}
inline constexpr std::size_t published_budget32_wire_ceiling=993184;
#ifdef OPENPOKER_ROLE_PROOF11_T56
static_assert(budget32_output_upper()==856096 && budget32_output_upper()<=published_budget32_wire_ceiling);
#else
static_assert(budget32_output_upper()==published_budget32_wire_ceiling);
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
inline constexpr std::size_t durable_manifest_bytes(std::size_t indexed) {
    return virtual_role_durable_snapshot::fixed_bytes+64*indexed;
}
inline constexpr std::uint64_t durable_manifest_phase_work(std::size_t indexed) {
    return 4096+64*durable_manifest_bytes(indexed);
}
inline constexpr std::uint64_t durable_metadata_work=4096;
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
inline constexpr std::uint64_t sequential_receipt_work=256;
inline constexpr std::size_t sequential_receipt_bytes=56;
#endif
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
inline constexpr std::uint64_t fresh_average_receipt_work=256;
inline constexpr std::size_t fresh_average_receipt_bytes=32;
#endif
inline constexpr std::size_t durable_output_upper(std::size_t epochs,const state::DurableBatchLimits& plan,Budget32 quota) {
    const auto index_upper=std::min(plan.persistent_rows,plan.prior_indexed+quota.row_visits);
    const auto rows_upper=std::min(index_upper,plan.prior_live+quota.row_visits);
    const auto slots_upper=std::min(plan.persistent_slots,plan.prior_slots+quota.slot_visits);
    return 200+4096+epochs*(432+32)+48*quota.row_visits+72*quota.slot_visits+
        64*tickets_per_world*epochs+(plan.terminal_export?
            checkpoint::header_bytes+checkpoint::row_bytes*rows_upper+checkpoint::slot_bytes*slots_upper:0)+
        296+104+(8+epochs*4*8+16)+272+40+budget32_receipt_bytes+24
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
        +sequential_receipt_bytes
#endif
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        +fresh_average_receipt_bytes
#endif
        ;
}
#endif
inline forecast::Forecast admit_budget32(Budget32 quota={}
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
        ,role::PhysicalProofDomain domain=role::PhysicalProofDomain::nine
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        ,std::size_t local_epochs=state::role_budget_epochs,const state::DurableBatchLimits& durable={}
#endif
        ) {
    auto model=forecast::domain(role::PersistentCarrier::compact,true);
    const auto former_catalog=model.catalog;
    const auto former_role=model.role;
    auto& l=model.role_limits;
    l.persistent=role::PersistentCarrier::compact_continuous;
    l.omit_zero_families=true;l.omit_uniform_policies=true;l.continuous_epochs=state::role_budget_epochs;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    l.continuous_epochs=local_epochs;l.durable=durable;
#endif
    l.proof9_quality=true;l.proof9_scheduled=true;l.proof9_leased_catalog=true;
    l.proof9_direct_stage=true;l.proof9_cold_backing=true;
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
    l.proof_domain=domain;
#endif
    l.holding_count=role::proof_holdings(l);l.rows=state::role_resume_stage_rows;l.slots=state::role_resume_stage_slots;
    l.catalog_blocks=quota.row_visits;l.total_rows=quota.row_visits;l.total_slots=quota.slot_visits;
    l.total_encounters=quota.encounters;l.total_quantized=quota.quantized;
    model.role=role::forecast(l);
    auto& catalog=model.catalog;
    catalog.max_public_blocks=quota.row_visits;catalog.max_information_rows_seen=quota.row_visits;
    catalog.max_action_slots_seen=quota.slot_visits;catalog.max_menus=menus;catalog.max_holding_count=l.holding_count;
    // Cold final export carries its immutable full-key descriptor; it never
    // performs another Catalog view.
    catalog.max_lookups=quota.row_visits;catalog.max_menu_actions=state::action_limit;catalog.combined_views=true;
    catalog.max_work=role::c::Catalog::work_forecast(catalog);
    catalog.max_metadata_entries=role::c::Catalog::metadata_word_forecast(catalog);
    catalog.max_metadata_payload_bits=64*catalog.max_metadata_entries;
    const auto epochs=l.continuous_epochs;
    model.history=model.history-former_role.storage.history_read_work+model.role.storage.history_read_work+
        (epochs-2)*forecast::history_per_world+model.role.extra_history_work-former_role.extra_history_work;
    using Prepared=training::prepared::PreparedPublicChance;
    const auto hands=l.holding_count;
    model.chance=Prepared::weighted_joint_setup_work_bound(hands,hands)+
        epochs*Prepared::weighted_joint_ticket_work_bound(hands,hands);
    model.component=model.role.storage.component_work+model.role.own_work;
    model.parent=1044096+epochs*model.raw.work()+512+128*quota.row_visits+64*quota.slot_visits+
        seeded::work_bound(epochs)+typed_receipt_work+512+256+budget32_receipt_work;
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    if(role::proof_profile(l)>=6) model.parent+=512+128*2652;
#endif
    constexpr auto request_bytes=forecast::input_cap;
    model.entries=model.entries-former_catalog.max_metadata_entries-former_role.entries-forecast::input_cap-model.output+
        catalog.max_metadata_entries+model.role.entries+request_bytes+budget32_spool_bytes;
    model.payload=model.payload-former_catalog.max_metadata_payload_bits-former_role.payload_bits-64*forecast::input_cap-8*model.output+
        catalog.max_metadata_payload_bits+model.role.payload_bits+64*request_bytes+8*budget32_spool_bytes;
    model.output=budget32_output_upper(quota);
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    if(durable.enabled) {
        const auto index_upper=std::min(durable.persistent_rows,durable.prior_indexed+quota.row_visits);
        const auto rows_upper=std::min(index_upper,durable.prior_live+quota.row_visits);
        const auto slots_upper=std::min(durable.persistent_slots,durable.prior_slots+quota.slot_visits);
        const auto old_bytes=durable.absolute_start?durable_manifest_bytes(durable.prior_indexed):0;
        const auto new_bytes=durable_manifest_bytes(index_upper);
        // Bounded raw manifest buffers (both images may coexist), while the
        // cold owner's metadata reserve already includes both directories.
        const auto manifest_buffers=4096+old_bytes+new_bytes;
        model.entries+=manifest_buffers;
        model.payload+=64*manifest_buffers;
        // Two separately bounded outer-manifest phases: input/authentication
        // and candidate serialization/hash/write. Old bytes are absent for genesis.
        model.parent+=durable_manifest_phase_work(index_upper)+
            (old_bytes?durable_manifest_phase_work(durable.prior_indexed):0)+durable_metadata_work;
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
        model.parent+=sequential_receipt_work;
#endif
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        model.parent+=fresh_average_receipt_work;
        model.entries+=8;model.payload+=512;
#endif
        if(durable.terminal_export)model.parent+=128*rows_upper+64*slots_upper;
        model.output=durable_output_upper(epochs,durable,quota);
    }
#endif
    // Charge the established complete wire ledger and a second complete pass
    // for the bounded scratch spool, not memory proportional to output bytes.
    model.work=training::template_cap+catalog.max_work+model.history+model.chance+model.component+
        model.parent+16*(model.output+request_bytes)+16*model.output;
    training::require(catalog.max_work<=42000000 && model.history<=training::history_cap &&
        model.chance<=training::chance_cap && model.component<=training::state_cap &&
        model.parent<=training::parent_cap && model.work<=training::work_cap &&
        model.entries<=training::entries_cap && model.payload<=training::payload_cap &&
        model.output<=budget32_output_upper() && model.output<=published_budget32_wire_ceiling,
        "bounded cold role composed preflight exceeds unchanged caps");
    return model;
}
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
inline forecast::Forecast admit_durable_batch(std::size_t local_epochs,const state::DurableBatchLimits& plan,Budget32 quota) {
    const bool fresh=plan.absolute_start==0;
    const auto allowed=fresh?Budget32{1100,3000,1250,450}:Budget32{400,1100,450,180};
    training::require(plan.enabled && plan.persistent_rows==state::role_budget_rows &&
        plan.persistent_slots==state::role_budget_slots &&
        role::durable_training_schedule(plan.absolute_start,local_epochs,plan.terminal_export) &&
        ((fresh && !plan.prior_indexed && !plan.prior_live && !plan.prior_slots && !plan.prior_extent) ||
         (!fresh && plan.prior_indexed>0 && plan.prior_indexed<=1100 && plan.prior_live>0 &&
          plan.prior_live<=plan.prior_indexed && plan.prior_slots>=2*plan.prior_live &&
          plan.prior_slots<=4*plan.prior_live && plan.prior_slots<=3000 &&
          plan.prior_extent>=state::cold::compact::minimum*plan.prior_live &&
          plan.prior_extent<=1100*state::cold::record_bytes)) &&
        quota.row_visits<=allowed.row_visits && quota.slot_visits<=allowed.slot_visits &&
        quota.encounters<=allowed.encounters && quota.quantized<=allowed.quantized,
        "full52 durable batch lifetime, predecessor, export and cumulative quota contract");
    return admit_budget32(quota,role::PhysicalProofDomain::full52_suit_orbit,local_epochs,plan);
}
#endif
#endif

} // namespace openpoker::virtual_role_checkpoint_resume
