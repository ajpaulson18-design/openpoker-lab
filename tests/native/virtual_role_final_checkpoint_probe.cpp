// Reuse the full existing traversal and its bounded input/output helpers.
// The old executable/default protocol remains independently buildable.
#define main openpoker_preserved_role_probe_main
#include "virtual_opponent_role_compact_probe.cpp"
#undef main
#ifdef OPENPOKER_ROLE_SEEDED
#include "../../native/virtual_role_seeded_tickets.hpp"
#endif

namespace {
inline constexpr std::uint64_t checkpoint_upper=512+128*408+64*1632;
// All raw records, one compact final state and its complete owner receipt.
inline constexpr std::uint64_t checkpoint_wire_upper=280+48+
    2*(432+48*204+72*816+64*204+32)+56+40*408+64*1632+296+24;
static_assert(checkpoint_wire_upper==285600 && checkpoint_wire_upper<=f::output_upper);
static_assert(checkpoint_upper<=2*512+3*816*(64+98));

template<bool ObserveFamilies=false>
void final_checkpoint(Output& out,r::Store& owner,r::c::Catalog& catalog,
                      r::h::History& history,p::PreparedPublicChance& chance,std::uint64_t& parent,
                      std::size_t local_epochs=2,r::e::FamilyStorage* totals=nullptr) {
    if constexpr (ObserveFamilies) t::require(totals!=nullptr,"family storage observation requires an owner");
    const auto& saved=owner.storage_receipt();
    const auto total_epochs=saved.restored_rows?r::e::role_continuous_epochs:local_epochs;
    const bool wide=total_epochs>=r::e::role_continuous_epochs;
    t::require(saved.commits==local_epochs && saved.export_calls==0 &&
        saved.current_rows<=(wide?total_epochs*r::e::role_resume_stage_rows:408) &&
        saved.current_slots<=(wide?total_epochs*r::e::role_resume_stage_slots:1632),
        "final checkpoint requires all local commits and no earlier export");
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    if(r::e::budgeted(owner.admitted_forecast().storage_limits))out.magic("OPLRCP04");
    else
#endif
    out.magic(total_epochs==r::e::role_five_epochs?"OPLRCP03":wide?"OPLRCP02":"OPLRCP01");
    words(out,std::array<std::uint64_t,6>{total_epochs,saved.current_rows,saved.current_slots,365,52,t::grid});
    parent+=512;std::size_t rows=0,slots=0;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    if(owner.admitted_forecast().storage_limits.cold_backing) {
        t::require(!ObserveFamilies,"cold final export has separate residency receipts");
        owner.visit_committed_cold([&](const r::e::cold::Record& record) {
            const auto shape=r::e::cold::shape_of(record);
            ++rows;slots+=shape.actions;parent+=128+64*shape.actions;
            for(std::size_t at=0;at<r::e::cold::descriptor_bytes+shape.actions*r::e::cold::action_bytes;at+=8)
                out.word(r::e::cold::word(record,at));
        });
    }else
#endif
    owner.visit_committed<ObserveFamilies>([&](auto id,std::span<const Integer> rr,std::span<const Integer> aa,
            std::span<const std::uint64_t> units,[[maybe_unused]] r::e::FamilyStorage families={}) {
        if constexpr (ObserveFamilies) {
            t::require(families.regret_slots<=families.regret_capacity && families.average_slots<=families.average_capacity &&
                families.policy_slots<=families.policy_capacity && families.regret_capacity<=r::e::action_limit &&
                families.average_capacity<=r::e::action_limit && families.policy_capacity<=r::e::action_limit,
                "role family storage bounded vector capacity");
            totals->regret_slots+=families.regret_slots;totals->regret_capacity+=families.regret_capacity;
            totals->average_slots+=families.average_slots;totals->average_capacity+=families.average_capacity;
            totals->policy_slots+=families.policy_slots;totals->policy_capacity+=families.policy_capacity;
        }
        const auto info=catalog.view(id);++rows;slots+=units.size();parent+=128;
        t::require(rr.size()==units.size() && aa.size()==units.size() && units.size()>=2 && units.size()<=4,
            "final checkpoint exact row shape");
        words(out,std::array<std::uint64_t,5>{info.actor,info.holding_index,info.public_ordinal,info.source_menu_ref,units.size()});
        for(std::size_t a=0;a<units.size();++a) {
            parent+=64;
            t::require(r::e::magnitude_bits(rr[a])<=371U+wide && aa[a]>=0 &&
                r::e::magnitude_bits(aa[a])<=54U+wide && units[a]<=t::grid,
                "final checkpoint compact scales and widths");
            out.integer(rr[a],6,true);out.integer(aa[a],1,false);out.word(units[a]);
        }
    });
    t::require(rows==saved.current_rows && slots==saved.current_slots,"final checkpoint complete committed row census");
    out.magic("OPLRRC01");const auto& x=owner.receipt();const auto& s=owner.storage_receipt();const auto& c=catalog.receipt();
    words(out,std::array<std::uint64_t,9>{x.own_work,x.encounters,x.frozen_reads,x.cache_hits,x.staged_rows,x.staged_slots,x.commits,x.peak_cache_rows,x.peak_cache_slots});
    words(out,std::array<std::uint64_t,15>{s.work,s.reads,s.staged_rows,s.staged_slots,s.commits,s.quantizer_work,s.quantized_rows,
        s.export_calls,s.export_rows,s.export_slots,s.current_rows,s.pending_rows,s.current_slots,s.pending_slots,s.peak_payload_bits});
    words(out,std::array<std::uint64_t,8>{c.work,c.lookups,c.public_blocks,c.information_rows_seen,c.action_slots_seen,c.menus,c.metadata_entries,c.metadata_payload_bits});
    out.word(history.receipt().work);const auto& q=chance.receipt();words(out,std::array<std::uint64_t,3>{q.modeled_work,q.rank_calls,q.joint_ticket_queries});
}
using Selectors=std::array<std::array<std::uint64_t,2>,2>;
inline constexpr std::array<std::uint64_t,2> normalizers{1624350,25908876};

template<class Callback>
void with_checkpoint_owners(const f::Forecast& model,std::uint64_t profile,Callback&& callback
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        ,std::unique_ptr<r::e::cold::Owner> backing={}
#endif
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
        ,bool inject_wrong_deck=false
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        ,bool inject_wrong_range=false
#endif
#endif
        ) {
        t::betting::Template source(t::configuration(),t::template_limits());f::g::Geometry geometry;
        f::g::census(source,source.root(),{},geometry);f::validate_source(source,geometry);
        const auto proof=model.role_limits.proof9_quality;
        t::require((proof && profile==r::proof_profile(model.role_limits)) || (!proof && profile<2),
            "checkpoint explicit fixture profile");
        std::array<std::vector<t::chance::WeightedHand>,2> ranges;
        if (proof) {
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
            if(profile==6 || profile==7) {
                for(auto& side:ranges) {side.reserve(1326);for(unsigned a=0;a<52;++a)for(unsigned b=a+1;b<52;++b)
                    side.push_back({{static_cast<std::uint8_t>(a),static_cast<std::uint8_t>(b)},std::bit_cast<std::uint64_t>(1.)});}
                if(inject_wrong_range)std::swap(ranges[0][0],ranges[0][1]);
            } else
#endif
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
            if(profile==4
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
                || profile==5
#endif
            ) {
                for(std::size_t seat=0;seat<2;++seat) {
                    for(std::size_t i=0;i<r::expanded_holdings[seat].size();++i) {
                        const auto weight=static_cast<double>(r::expanded_weights[seat][i])/8.;
                        ranges[seat].push_back({r::expanded_holdings[seat][i],std::bit_cast<std::uint64_t>(weight)});
                    }
                }
            } else
#endif
            for (std::size_t seat=0;seat<2;++seat) ranges[seat].assign(t::ranges[seat].begin(),t::ranges[seat].end());
        } else for(auto& side:ranges){side.reserve(1326);for(unsigned a=0;a<52;++a)for(unsigned b=a+1;b<52;++b)
            side.push_back({{static_cast<std::uint8_t>(a),static_cast<std::uint8_t>(b)},
                std::bit_cast<std::uint64_t>(profile?static_cast<double>(side.size()%7+1):1.)});}
        const auto deck=proof?r::proof_deck(model.role_limits):p::DeckDefinition::full52();t::chance::Limits chance_limits;
        const auto hands=model.role_limits.holding_count;
        chance_limits.max_hands_per_side=hands;chance_limits.max_integer_bits=181;chance_limits.max_modeled_work=model.chance;
        chance_limits.max_storage_entries=t::chance_entries;chance_limits.max_integer_payload_bits=t::chance_payload;
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
        constexpr std::array<std::uint8_t,11> reduced_cards{0,1,16,17,24,32,33,35,37,43,48};
        const auto chance_deck=inject_wrong_deck?p::DeckDefinition::reduced(reduced_cards):deck;
#else
        const auto& chance_deck=deck;
#endif
        p::PreparedPublicChance chance(ranges[0],ranges[1],p::Purpose::joint_tickets_v1,chance_deck,chance_limits);
        t::require(chance.normalizer_integer()==(proof?r::proof_normalizer(model.role_limits):normalizers[profile]),"checkpoint independent normalizer");
        r::h::Limits history_limits;history_limits.work=model.history;history_limits.nodes=1105;history_limits.entries=32*1105+1;
        history_limits.owned_bytes=t::history_bytes;history_limits.depth=15;
        r::h::History history(source,deck,history_limits);r::c::Catalog catalog(history,{hands,hands},model.catalog);
        r::Store owner(catalog,history,chance,{hands,hands},model.role_limits
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
            ,std::move(backing)
#endif
        );
        callback(source,history,catalog,chance,owner);
}

template<class Schedule>
void train_checkpoint(const f::Forecast& model,std::uint64_t profile,const Selectors& selectors,Schedule& schedule) {
    with_checkpoint_owners(model,profile,[&](const auto& source,auto& history,auto& catalog,auto& chance,auto& owner) {
        Output out;
        schedule.prefix(out);
        out.magic("OPLRFC01");words(out,std::array<std::uint64_t,28>{3,profile,52,1326,1326,2,t::grid,365,52,625,364,704,181,
            model.work,model.entries,model.payload,model.output,f::input_cap,model.catalog.max_work,model.history,model.chance,model.component,model.parent,
            model.catalog.max_lookups,model.catalog.max_metadata_entries,model.role.own_work,model.role.storage.component_work,model.role.work});
        words(out,std::array<std::uint64_t,6>{model.raw.scale,model.raw.mix,model.raw.regret,model.raw.average,model.raw.stage,model.raw.walk});
        words(out,std::array<std::uint64_t,6>{1,2,365,52,371,54});
        std::uint64_t parent=1044096;
        for(unsigned i=0;i<2;++i)owner.apply_world(selectors[i][0],selectors[i][1],[&](r::Store::Epoch& epoch,const r::Certificate& sample) {
            auto tickets=schedule.tickets(i);
            w::BasicWalk<decltype(tickets)> walk(source,history,epoch,sample,std::move(tickets),model.raw);
            walk.run();
            schedule.observe(i,walk.complete_ticket_source());
            raw_world(out,i+1,sample,walk);
            for(const auto value:walk.actual_work())parent+=value;
        });
        final_checkpoint(out,owner,catalog,history,chance,parent);
        parent+=schedule.receipt(out);
        t::require(!owner.failed() && parent<=model.parent && history.receipt().work<=model.history && catalog.receipt().work<=model.catalog.max_work &&
            chance.receipt().modeled_work==model.chance && owner.storage_receipt().work+owner.storage_receipt().quantizer_work+owner.receipt().own_work<=model.component,
            "final checkpoint complete actual owner ledgers");
        out.magic("OPLRCF01");out.word(parent);out.word(out.size()+8);
        t::require(out.size()<=checkpoint_wire_upper+schedule.extra_bytes(),"final checkpoint complete wire bound");
#ifdef _WIN32
        t::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"checkpoint binary stdout mode");
#endif
        out.publish();
    });
}

#ifdef OPENPOKER_ROLE_SEEDED
namespace seeded=openpoker::virtual_role_seeded_tickets;
template<std::size_t Epochs>
struct SeededSchedule {
    static_assert(Epochs==2 || Epochs==r::e::role_continuous_epochs || Epochs==r::e::role_five_epochs
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
        || Epochs==r::e::role_budget_epochs
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        || Epochs==16
#endif
    );
    static constexpr std::uint64_t wire_extension=176;
    static_assert(checkpoint_wire_upper+wire_extension<=f::output_upper);
    static_assert(checkpoint_upper+seeded::t2_work<=2*512+3*816*(64+98));
    const std::uint64_t profile,first;
    const std::array<std::uint64_t,4> seed_words;
    const seeded::stream::Stream stream;
    std::array<seeded::stream::WorldDraw,Epochs> worlds{};
    std::array<std::array<std::size_t,2>,Epochs> action_blocks{};
    std::uint64_t total_tickets=0;
    static seeded::stream::Seed seed_bytes(const std::array<std::uint64_t,4>& source) {
        seeded::stream::Seed seed{};
        for(std::size_t i=0;i<seed.size();++i)seed[i]=static_cast<std::uint8_t>(source[i/8]>>(8*(i%8)));
        return seed;
    }
    static seeded::stream::Stream stream_for(std::uint64_t p,const std::array<std::uint64_t,4>& seed) {
        if(p==2)return seeded::stream::Stream(seed_bytes(seed),seeded::stream::Proof9Domain{});
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
        if(p==3)return seeded::stream::Stream(seed_bytes(seed),seeded::stream::Proof11Domain{});
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
        if(p==4)return seeded::stream::Stream(seed_bytes(seed),seeded::stream::Proof11ExpandedDomain{});
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
        if(p==5)return seeded::stream::Stream(seed_bytes(seed),seeded::stream::Full52ExpandedDomain{});
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        if(p==6 || p==7)return seeded::stream::Stream(seed_bytes(seed),seeded::stream::Full52UniformDomain{});
#endif
#endif
#endif
#endif
        return seeded::stream::Stream(seed_bytes(seed),static_cast<unsigned>(p));
    }
    SeededSchedule(std::uint64_t p,std::uint64_t start,std::array<std::uint64_t,4> seed)
        :profile(p),first(start),seed_words(seed),stream(stream_for(p,seed)) {
        for (std::size_t i=0;i<Epochs;++i) worlds[i]=stream.world_with_census(first+i);
    }
    void prefix(Output& out) const {
        out.magic("OPLRSE01");words(out,std::array<std::uint64_t,10>{1,profile,2,first,first+2,
              seed_words[0],seed_words[1],seed_words[2],seed_words[3],seeded::t2_work});
    }
    seeded::Tickets tickets(std::size_t i) const {
        return {stream,first+i,worlds[i].selectors};
    }
    void observe(std::size_t i,const seeded::Tickets& value) {
        action_blocks[i]=value.blocks();
        total_tickets+=value.count();
    }
    std::uint64_t receipt(Output& out) const {
        std::uint64_t blocks=1;
        for(std::size_t i=0;i<Epochs;++i) {
            for(const auto n:worlds[i].blocks){t::require(n>=1 && n<=8,"seeded chance block receipt");blocks+=n;}
            for(const auto n:action_blocks[i])blocks+=n;
        }
        const auto actual=seeded::setup_work+blocks*seeded::compression_work+total_tickets*seeded::ticket_work;
        t::require(blocks<=1+43*Epochs && total_tickets<=204*Epochs && actual<=seeded::work_bound(Epochs),
            "seeded complete source ledger");
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        if constexpr(Epochs==16)out.magic("OPLRSR16");
        else
#endif
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
        if constexpr(Epochs==r::e::role_budget_epochs)out.magic("OPLRSR04");
        else
#endif
        out.magic(Epochs==2?"OPLRSR01":Epochs==r::e::role_five_epochs?"OPLRSR03":"OPLRSR02");
        for (const auto& world:worlds) words(out,world.blocks);
        for (const auto& counts:action_blocks) words(out,counts);
        out.word(total_tickets);out.word(actual);
        return actual;
    }
    static constexpr std::uint64_t extra_bytes(){return wire_extension;}
};
#else
struct SuppliedSchedule {
    std::array<std::array<std::vector<std::uint64_t>,2>,2> tapes;
    void prefix(Output&) const {}
    w::TapeTickets tickets(std::size_t i) const {return {tapes[i][0],tapes[i][1]};}
    void observe(std::size_t,const w::TapeTickets&) const {}
    std::uint64_t receipt(Output&) const {return 0;}
    static constexpr std::uint64_t extra_bytes(){return 0;}
};
#endif
}

#ifndef OPENPOKER_ROLE_FINAL_CHECKPOINT_ENTRY
#define OPENPOKER_ROLE_FINAL_CHECKPOINT_ENTRY main
#endif
int OPENPOKER_ROLE_FINAL_CHECKPOINT_ENTRY(int argc,char** argv) {
    try {
        t::require(argc==2,"one explicit bounded final-checkpoint request file required");
        const auto model=f::domain(r::PersistentCarrier::compact,true);
        Input input{std::filesystem::path(argv[1])};
        Selectors selectors{};
#ifdef OPENPOKER_ROLE_SEEDED
        input.magic("OPLRSI01");
        const auto version=input.word(),profile=input.word(),epochs=input.word(),first=input.word();
        t::require(version==1 && profile<2 && epochs==2 && first<=std::numeric_limits<std::uint64_t>::max()-2,
                   "unsupported seeded checkpoint version/profile/lifetime/absolute epoch");
        std::array<std::uint64_t,4> seed{};
        for(auto& word:seed)word=input.word();
        input.end();
        SeededSchedule<2> schedule(profile,first,seed);
        for(std::size_t i=0;i<2;++i)selectors[i]=schedule.worlds[i].selectors;
#else
        input.magic();
        const auto version=input.word(),profile=input.word(),epochs=input.word();
        t::require(version==1 && profile<2 && epochs==2,"unsupported checkpoint profile/version/lifetime");
        for(auto& pair:selectors){pair={input.word(),input.word()};t::require(pair[0]<normalizers[profile] && pair[1]<34246080,"checkpoint selector domain");}
        std::array<std::array<std::uint64_t,2>,2> sizes{};
        for(auto& pair:sizes){pair={input.word(),input.word()};t::require(pair[0]<=204 && pair[1]<=204 && pair[0]+pair[1]<=204,"checkpoint complete ticket extent");}
        SuppliedSchedule schedule;
        for(std::size_t i=0;i<2;++i)for(std::size_t target=0;target<2;++target) {
            auto& tape=schedule.tapes[i][target];
            tape.reserve(static_cast<std::size_t>(sizes[i][target]));
            for(std::uint64_t n=0;n<sizes[i][target];++n){const auto value=input.word();t::require(value<t::grid,"checkpoint Q52 ticket");tape.push_back(value);}
        }
        input.end();
#endif
        train_checkpoint(model,profile,selectors,schedule);
        return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
