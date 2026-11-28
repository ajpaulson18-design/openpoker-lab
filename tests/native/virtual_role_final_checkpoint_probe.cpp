// Reuse the full existing traversal and its bounded input/output helpers.
// The old executable/default protocol remains independently buildable.
#define main openpoker_preserved_role_probe_main
#include "virtual_opponent_role_compact_probe.cpp"
#undef main

namespace {
inline constexpr std::uint64_t checkpoint_upper=512+128*408+64*1632;
// All raw records, one compact final state and its complete owner receipt.
inline constexpr std::uint64_t checkpoint_wire_upper=280+48+
    2*(432+48*204+72*816+64*204+32)+56+40*408+64*1632+296+24;
static_assert(checkpoint_wire_upper==285600 && checkpoint_wire_upper<=f::output_upper);
static_assert(checkpoint_upper<=2*512+3*816*(64+98));

void final_checkpoint(Output& out,r::Store& owner,r::c::Catalog& catalog,
                      r::h::History& history,p::PreparedPublicChance& chance,std::uint64_t& parent) {
    const auto& saved=owner.storage_receipt();
    t::require(saved.commits==2 && saved.export_calls==0 && saved.current_rows<=408 && saved.current_slots<=1632,
        "final checkpoint requires two committed epochs and no earlier export");
    out.magic("OPLRCP01");
    words(out,std::array<std::uint64_t,6>{2,saved.current_rows,saved.current_slots,365,52,t::grid});
    parent+=512;std::size_t rows=0,slots=0;
    owner.visit_committed([&](auto id,std::span<const Integer> rr,std::span<const Integer> aa,std::span<const std::uint64_t> units) {
        const auto info=catalog.view(id);++rows;slots+=units.size();parent+=128;
        t::require(rr.size()==units.size() && aa.size()==units.size() && units.size()>=2 && units.size()<=4,
            "final checkpoint exact row shape");
        words(out,std::array<std::uint64_t,5>{info.actor,info.holding_index,info.public_ordinal,info.source_menu_ref,units.size()});
        for(std::size_t a=0;a<units.size();++a) {
            parent+=64;
            t::require(r::e::magnitude_bits(rr[a])<=371 && aa[a]>=0 && r::e::magnitude_bits(aa[a])<=54 && units[a]<=t::grid,
                "final checkpoint fixed T2 compact scales and widths");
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
}

int main(int argc,char** argv) {
    try {
        t::require(argc==2,"one explicit bounded final-checkpoint ticket file required");
        // Keep the complete old conservative reservation, including two
        // canonical observer exports. Their 398,624 additional parent units
        // cover this final-only encoder's 157,184 worst units. No ceiling rises.
        const auto model=f::domain(r::PersistentCarrier::compact,true);
        Input input{std::filesystem::path(argv[1])};input.magic();
        const auto version=input.word(),profile=input.word(),epochs=input.word();
        t::require(version==1 && profile<2 && epochs==2,"unsupported checkpoint profile/version/lifetime");
        const std::array<std::uint64_t,2> normalizers{1624350,25908876};
        std::array<std::array<std::uint64_t,2>,2> selectors{};
        for(auto& pair:selectors){pair={input.word(),input.word()};t::require(pair[0]<normalizers[profile] && pair[1]<34246080,"checkpoint selector domain");}
        std::array<std::array<std::uint64_t,2>,2> sizes{};
        for(auto& pair:sizes){pair={input.word(),input.word()};t::require(pair[0]<=204 && pair[1]<=204 && pair[0]+pair[1]<=204,"checkpoint complete ticket extent");}
        std::array<std::array<std::vector<std::uint64_t>,2>,2> tapes;
        for(std::size_t i=0;i<2;++i)for(std::size_t target=0;target<2;++target) {
            tapes[i][target].reserve(static_cast<std::size_t>(sizes[i][target]));
            for(std::uint64_t n=0;n<sizes[i][target];++n){const auto value=input.word();t::require(value<t::grid,"checkpoint Q52 ticket");tapes[i][target].push_back(value);}
        }
        input.end();
        t::betting::Template source(t::configuration(),t::template_limits());f::g::Geometry geometry;
        f::g::census(source,source.root(),{},geometry);f::validate_source(source,geometry);
        std::array<std::vector<t::chance::WeightedHand>,2> ranges;
        for(auto& side:ranges){side.reserve(1326);for(unsigned a=0;a<52;++a)for(unsigned b=a+1;b<52;++b)
            side.push_back({{static_cast<std::uint8_t>(a),static_cast<std::uint8_t>(b)},
                std::bit_cast<std::uint64_t>(profile?static_cast<double>(side.size()%7+1):1.)});}
        const auto deck=p::DeckDefinition::full52();t::chance::Limits chance_limits;
        chance_limits.max_hands_per_side=1326;chance_limits.max_integer_bits=181;chance_limits.max_modeled_work=model.chance;
        chance_limits.max_storage_entries=t::chance_entries;chance_limits.max_integer_payload_bits=t::chance_payload;
        p::PreparedPublicChance chance(ranges[0],ranges[1],p::Purpose::joint_tickets_v1,deck,chance_limits);
        t::require(chance.normalizer_integer()==normalizers[profile],"checkpoint independent normalizer");
        r::h::Limits history_limits;history_limits.work=model.history;history_limits.nodes=1105;history_limits.entries=32*1105+1;
        history_limits.owned_bytes=t::history_bytes;history_limits.depth=15;
        r::h::History history(source,deck,history_limits);r::c::Catalog catalog(history,{1326,1326},model.catalog);
        r::Store owner(catalog,history,chance,{1326,1326},model.role_limits);Output out;
        out.magic("OPLRFC01");words(out,std::array<std::uint64_t,28>{3,profile,52,1326,1326,2,t::grid,365,52,625,364,704,181,
            model.work,model.entries,model.payload,model.output,f::input_cap,model.catalog.max_work,model.history,model.chance,model.component,model.parent,
            model.catalog.max_lookups,model.catalog.max_metadata_entries,model.role.own_work,model.role.storage.component_work,model.role.work});
        words(out,std::array<std::uint64_t,6>{model.raw.scale,model.raw.mix,model.raw.regret,model.raw.average,model.raw.stage,model.raw.walk});
        words(out,std::array<std::uint64_t,6>{1,2,365,52,371,54});
        std::uint64_t parent=1044096;
        for(unsigned i=0;i<2;++i)owner.apply_world(selectors[i][0],selectors[i][1],[&](r::Store::Epoch& epoch,const r::Certificate& sample) {
            w::Walk walk(source,history,epoch,sample,{tapes[i][0],tapes[i][1]},model.raw);walk.run();raw_world(out,i+1,sample,walk);
            for(const auto value:walk.actual_work())parent+=value;
        });
        final_checkpoint(out,owner,catalog,history,chance,parent);
        t::require(!owner.failed() && parent<=model.parent && history.receipt().work<=model.history && catalog.receipt().work<=model.catalog.max_work &&
            chance.receipt().modeled_work==model.chance && owner.storage_receipt().work+owner.storage_receipt().quantizer_work+owner.receipt().own_work<=model.component,
            "final checkpoint complete actual owner ledgers");
        out.magic("OPLRCF01");out.word(parent);out.word(out.size()+8);
        t::require(out.size()<=checkpoint_wire_upper,"final checkpoint complete wire bound");
#ifdef _WIN32
        t::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"checkpoint binary stdout mode");
#endif
        out.publish();return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
