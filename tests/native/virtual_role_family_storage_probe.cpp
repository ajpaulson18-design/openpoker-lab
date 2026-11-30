#define OPENPOKER_ROLE_CONTINUOUS_ENTRY openpoker_preserved_continuous_main
#include "virtual_role_checkpoint_continuous_probe.cpp"
#include <sstream>

namespace {
inline constexpr std::size_t observation_bytes=80;
inline constexpr std::uint64_t observation_work(std::size_t rows) {return 256+128*rows;}

f::Forecast observed_model(bool omit) {
    auto model=resume::admit(r::PersistentCarrier::compact_continuous,omit);
    model.parent+=observation_work(resume::rows);
    model.work+=observation_work(resume::rows)+16*observation_bytes;
    model.output+=observation_bytes;
    model.entries+=observation_bytes;
    model.payload+=8*observation_bytes;
    t::require(model.parent<=t::parent_cap && model.work<=t::work_cap && model.output<=f::output_upper &&
        model.entries<=t::entries_cap && model.payload<=t::payload_cap,"role family observation before preparation");
    return model;
}

void controls() {
    using Storage=r::e::Store;
    r::c::Limits c{1,2,8,1,2,32,0,0,0};
    c.max_work=r::c::Catalog::work_forecast(c);
    c.max_metadata_entries=r::c::Catalog::metadata_word_forecast(c);
    c.max_metadata_payload_bits=64*c.max_metadata_entries;
    r::e::Limits l;
    l.max_stage_rows=2;l.max_stage_slots=8;l.max_rows_touched=8;l.max_slots_touched=32;
    l.max_reads=8;l.catalog_max_public_blocks=1;l.catalog_max_holding_count=2;l.policy_reads_per_row=1;
    l.max_epochs=4;l.omit_zero_families=true;
    const auto storage=r::e::forecast(l);
    t::require(t::template_cap+t::history_cap+2*(storage.work+c.max_work)+1'000'000<=t::work_cap &&
        131072+35361+2*(storage.entries+c.max_metadata_entries)+8192<=t::entries_cap &&
        131072*64ULL+8*t::history_bytes+2*(storage.payload_bits+c.max_metadata_payload_bits)+8*8192<=t::payload_cap,
        "family controls complete budget before owners");
    t::betting::Template source(t::configuration(),t::template_limits());
    r::h::Limits h;
    h.work=t::history_cap;h.nodes=1105;h.entries=35361;h.owned_bytes=t::history_bytes;h.depth=15;
    r::h::History history(source,p::DeckDefinition::reduced(t::deck_cards),h);
    const Integer d=Integer(1)<<365;
    const Integer q=Integer(1)<<52;
    std::ostringstream output;
    for (bool omit:{false,true}) {
        l.omit_zero_families=omit;
        r::c::Catalog catalog(history,{2,2},c);
        Storage owner(catalog,history,{2,2},l,r::e::ArithmeticContract::weighted_joint_role_continuous);
        for(unsigned step=0;step<4;++step) {
            std::array<r::c::RowId,2> ids{};
            {
                auto lease=owner.begin_epoch(r::e::ProposalLaw::true_joint);
                const auto first=lease.frozen_policy(history.root(),0,0);
                const auto second=lease.frozen_policy(history.root(),0,1);
                t::require(first.units.size()==4 && second.units.size()==4,"family control complete frozen menu");
                ids={first.id,second.id};
                lease.seal_raw_walk(2,8,2);
                std::array<Integer,4> rr0{},rr1{},aa0{},aa1{};
                if(step==0) {rr0[0]=d;rr0[1]=-d;}
                if(step==1 || step==3) {
                    for(std::size_t i=0;i<4;++i){aa0[i]=first.units[i];aa1[i]=second.units[i];}
                }
                if(step==2) {rr1[1]=d;rr1[3]=-d;}
                if(step==3) rr0[1]=d;
                lease.stage(ids[0],rr0,aa0,q,d);
                lease.stage(ids[1],rr1,aa1,q,d);
            }
            owner.commit();
            std::size_t rows=0;
            owner.visit_committed<true>([&](auto id,std::span<const Integer> rr,std::span<const Integer> aa,
                    std::span<const std::uint64_t> units,r::e::FamilyStorage families) {
                t::require((id==ids[0] || id==ids[1]) && units.size()==4 && rr.size()==4 && aa.size()==4,
                    "family control full restored row identity and shape");
                ++rows;
                output<<"ROW "<<omit<<' '<<step+1<<' '<<(id==ids[1]);
                for(std::size_t i=0;i<4;++i) output<<' '<<rr[i]<<' '<<aa[i]<<' '<<units[i];
                output<<' '<<families.regret_slots<<' '<<families.average_slots<<' '
                    <<families.regret_capacity<<' '<<families.average_capacity<<'\n';
            });
            t::require(rows==(step==0?1:2) && owner.receipt().commits==step+1 && !owner.failed(),
                "family control complete published epoch");
        }
    }
    auto wrong=r::Limits{};
    wrong.persistent=r::PersistentCarrier::compact;wrong.omit_zero_families=true;
    bool refused=false;
    try {(void)r::forecast(wrong);}catch(const std::exception&){refused=true;}
    t::require(refused,"family layout accepted legacy carrier");
    output<<"PASS 14 168 1\n";
    const auto report=output.str();
    t::require(report.size()<=8192 && history.receipt().work<=t::history_cap,"family controls complete output and History limits");
    std::cout<<report;
}
} // namespace

int main(int argc,char** argv) {
    try {
        if(argc==2 && std::string_view(argv[1])=="--controls") {controls();return 0;}
        t::require(argc==3,"role family request file and explicit storage layout required");
        const std::string_view mode=argv[2];
        t::require(mode=="dense" || mode=="omit-zero-families","role family unknown storage layout");
        const bool omit=mode=="omit-zero-families";
        const auto model=observed_model(omit);
        train_continuous(model,read_continuous_request(std::filesystem::path(argv[1])),
            [&](Output& out,auto& owner,auto& catalog,auto& history,auto& chance,std::uint64_t& parent) {
                r::e::FamilyStorage totals;
                final_checkpoint<true>(out,owner,catalog,history,chance,parent,epochs,&totals);
                const auto rows=owner.storage_receipt().current_rows;
                const auto work=observation_work(rows);
                parent+=work;
                out.magic("OPLRFS01");
                words(out,std::array<std::uint64_t,9>{1,omit,rows,totals.regret_slots,totals.average_slots,
                    totals.regret_capacity,totals.average_capacity,sizeof(Integer),work});
            });
        return 0;
    } catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
