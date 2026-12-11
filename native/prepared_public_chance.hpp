#pragma once
// Prepared q=1 integer contractions only. The parent owns money, fixed-game
// scaling, output lifetime and complete training admission. No pair/world table.
#include "full_deck_public_chance.hpp"
#include <bit>
#include <functional>
#include <memory>

namespace openpoker::prepared_public_chance {
namespace chance = full_deck_public_chance;
namespace detail = exact_selected_kernel::detail;
using chance::Integer;
using chance::Hand;
using chance::WeightedHand;
using chance::TerminalKind;
using chance::KernelError;
using chance::ErrorCode;
using chance::Limits;
using chance::DeckDefinition;

enum class RankCacheKey { ordered_prefix, board_set };
enum class RankCacheIndex { linear, sorted_board_set };
enum class ContractionKernel { blocker_buckets, sparse_pairs };
enum class Purpose { legacy_contractions, joint_tickets_v1 };

struct Contraction {
    std::vector<Integer> numerators;
    std::uint64_t prefix_divisor = 1;
    std::size_t reach_exponent = 0;
};
struct ContractionScale {
    std::uint64_t prefix_divisor;
    std::size_t reach_exponent;
};
struct ReachInput {
    std::span<const Integer> numerators;
    std::size_t exponent;
};
struct Receipt {
    std::uint64_t modeled_work = 0, prior_work = 0, setup_work = 0,
        input_work = 0, cache_lookup_work = 0, rank_work = 0,
        sort_work = 0, contraction_work = 0,
        joint_ticket_work = 0, joint_ticket_setup_work = 0,
        joint_ticket_decode_work = 0, joint_ticket_board_work = 0,
        joint_ticket_rank_work = 0, joint_ticket_margin_work = 0;
    std::size_t retained_entries = 0, peak_scratch_entries = 0,
        peak_live_entries = 0, retained_integer_payload_bits = 0,
        peak_integer_payload_bits = 0, peak_integer_bits = 0,
        rank_calls = 0, cache_hits = 0, cache_misses = 0, cache_evictions = 0,
        completed_contractions = 0, query_array_admissions = 0, sparse_pair_visits = 0,
        weighted_families = 0, weighted_showdowns = 0,
        joint_ticket_queries = 0, joint_ticket_decodes = 0,
        joint_ticket_board_unranks = 0;
};

struct RankIndexReceipt {
    std::size_t capacity=0, entries=0, size=0;
    std::uint64_t searches=0, updates=0, lookup_work=0, update_work=0, setup_work=0;
};

class PreparedPublicChance final {
    struct JointSourceRow { Hand hand{}; std::uint64_t value=0; };
public:
    // Borrowed certificate for one exact ticket/rank pair. It is intentionally
    // noncopyable and valid only during the callback that receives it.
    class JointTicketCertificate final {
        friend class PreparedPublicChance;
        PreparedPublicChance* owner_ = nullptr;
        std::uint64_t generation_ = 0;
        std::uint64_t private_ticket_ = 0, board_rank_ = 0;
        std::array<std::size_t,2> holding_indices_{};
        std::array<Hand,2> holdings_{};
        std::array<std::uint8_t,5> board_{};
        int showdown_sign_ = 0;
        JointTicketCertificate(PreparedPublicChance* owner,std::uint64_t generation,
                std::uint64_t ticket,std::uint64_t rank,std::array<std::size_t,2> indices,
                std::array<Hand,2> holdings,std::array<std::uint8_t,5> board,int sign)
            :owner_(owner),generation_(generation),private_ticket_(ticket),board_rank_(rank),
             holding_indices_(indices),holdings_(holdings),board_(board),showdown_sign_(sign) {}
    public:
        JointTicketCertificate(const JointTicketCertificate&)=delete;
        JointTicketCertificate& operator=(const JointTicketCertificate&)=delete;
        JointTicketCertificate(JointTicketCertificate&&)=delete;
        JointTicketCertificate& operator=(JointTicketCertificate&&)=delete;
        void require_active() const {
            if (!owner_) throw KernelError(ErrorCode::invalid_query,"empty joint ticket certificate");
            owner_->require_active_joint_certificate(*this);
        }
        [[nodiscard]] const std::array<std::size_t,2>& holding_indices() const {
            require_active(); return holding_indices_;
        }
        [[nodiscard]] const std::array<Hand,2>& holdings() const {
            require_active(); return holdings_;
        }
        [[nodiscard]] const std::array<std::uint8_t,5>& board() const {
            require_active(); return board_;
        }
        [[nodiscard]] int showdown_sign() const { require_active(); return showdown_sign_; }
        [[nodiscard]] std::uint64_t private_ticket() const { require_active(); return private_ticket_; }
        [[nodiscard]] std::uint64_t board_rank() const { require_active(); return board_rank_; }
        [[nodiscard]] Purpose purpose() const { require_active(); return owner_->purpose_; }
        [[nodiscard]] std::array<std::size_t,2> declared_hand_counts() const {
            require_active(); return owner_->declared_hand_counts();
        }
        [[nodiscard]] const DeckDefinition& deck() const { require_active(); return owner_->deck_; }
    };
private:
    struct Bucket { Integer total = 0; std::array<Integer,52> cards{}; };
    struct TicketState {
        std::array<std::vector<JointSourceRow>,2> rows;
        std::vector<std::uint16_t> opponent;
        std::vector<std::uint64_t> cdf;
        Bucket bucket;
        std::array<int,2> scale_power{};
        std::array<boost::multiprecision::uint128_t,2> scale_gcd{};
    };
    struct WeightedMass { Integer value=0; std::size_t bits=0; };
    struct WeightedLane {
        std::array<WeightedMass,2> inline_masses{};
        std::vector<WeightedMass> wide_masses;
        std::span<WeightedMass> masses;
        std::size_t exponent=0;
    };
    struct WeightedFamily {
        std::array<WeightedLane,2> lanes;
        std::size_t entries=0, payload=0, max_bits=0;
    };
    struct SparsePairCost {
        std::size_t scratch_entries=0;
        std::uint64_t scratch_payload_bits=0;
    };
    struct Plane {
        std::array<std::uint8_t,sizeof(std::uint64_t)> board_key{};
        std::array<std::vector<detail::Rank>,2> ranks;
        std::array<std::vector<std::size_t>,2> order;
        std::array<std::vector<unsigned char>,2> unblocked;
        std::uint64_t stamp = 0;
        bool valid = false;
    };
    struct IndexEntry { std::uint64_t key=0; std::size_t slot=0; };
    struct RankIndex {
        std::unique_ptr<IndexEntry[]> entries;
        std::size_t size=0;
        std::uint64_t searches=0, updates=0, lookup_work=0, update_work=0, setup_work=0;
    };
    // Owner metadata, returned diagnostics and bounded search/update scalars.
    static constexpr std::size_t index_fixed_entries=32;
    static constexpr std::size_t index_entry_words=(sizeof(IndexEntry)+7)/8;
    static constexpr std::size_t missing = std::numeric_limits<std::size_t>::max();
    static constexpr std::uint64_t joint_ticket_max_work=16'384;
    // The linear inclusion/exclusion CDF keeps the 53-cell aggregate bucket
    // live alongside the ticket and certificate scalars. Every bucket cell is
    // at most 11 (four magnitude bits); the 1,024-bit reserve covers those 53
    // cells plus bounded CDF temporaries and certificate integers.
    static constexpr std::size_t joint_ticket_max_entries=128;
    static constexpr std::size_t joint_ticket_max_payload_bits=1'024;
    static constexpr std::uint64_t joint_ticket_setup_reserve=512;
    static constexpr std::uint64_t joint_ticket_decode_reserve=2'048;
    static constexpr std::uint64_t joint_ticket_board_reserve=2'048;
    static constexpr std::uint64_t joint_ticket_rank_reserve=8'192;
    static constexpr std::uint64_t joint_ticket_margin_reserve=3'584;
    static constexpr std::size_t dense_pair_slots=1326;
    static constexpr std::size_t joint_ticket_source_scratch=256;
    using Fixed128 = boost::multiprecision::uint128_t;
    [[noreturn]] static void fail(ErrorCode code,const char* text) { throw KernelError(code,text); }
    static std::uint64_t add(std::uint64_t a,std::uint64_t b) { return detail::checked_add_count(a,b); }
    static std::uint64_t mul(std::uint64_t a,std::uint64_t b) { return detail::checked_mul_count(a,b); }
    static std::size_t width(const Integer& n) { return detail::magnitude_bits(n); }
    static std::size_t lg(std::size_t n) { return n<=1 ? 0 : std::bit_width(n-1); }
    static std::uint64_t words(std::size_t bits) { return std::max<std::uint64_t>(1,(bits+63)/64); }
    // Logical 64-bit operand ledger, not a Boost allocation/CPU/RSS promise.
    // A copy scans/writes one operand; an add/subtract scans two and writes one.
    // A multiply admits schoolbook word products plus operand/result passes.
    static std::uint64_t copy_cost(std::size_t b) { return 1+2*words(b); }
    static std::uint64_t add_cost(std::size_t b) { return 2+3*words(b); }
    static std::uint64_t multiply_cost(std::size_t a,std::size_t b) {
        const auto x=words(a),y=words(b);
        return add(2+2*(x+y),mul(x,y));
    }
    void charge(std::uint64_t work,std::uint64_t& category) {
        if (work>limits_.max_modeled_work-receipt_.modeled_work)
            fail(ErrorCode::modeled_work_limit,"prepared cumulative work exceeded");
        receipt_.modeled_work+=work; category+=work;
    }
    void admit(std::size_t retained_add,std::size_t payload_add,std::size_t scratch,
               std::size_t scratch_payload,std::size_t bits) {
        if (bits>limits_.max_integer_bits)
            fail(ErrorCode::integer_bit_limit,"prepared integer width exceeded");
        const auto retained=add(receipt_.retained_entries,retained_add);
        const auto live=add(retained,scratch);
        if (live>limits_.max_storage_entries)
            fail(ErrorCode::storage_limit,"prepared live entries exceeded");
        const auto payload=add(receipt_.retained_integer_payload_bits,payload_add);
        if (add(payload,scratch_payload)>limits_.max_integer_payload_bits)
            fail(ErrorCode::integer_payload_limit,"prepared live integer payload exceeded");
        receipt_.retained_entries=static_cast<std::size_t>(retained);
        receipt_.retained_integer_payload_bits=static_cast<std::size_t>(payload);
        receipt_.peak_scratch_entries=std::max(receipt_.peak_scratch_entries,scratch);
        receipt_.peak_live_entries=std::max(receipt_.peak_live_entries,static_cast<std::size_t>(live));
        receipt_.peak_integer_payload_bits=std::max(receipt_.peak_integer_payload_bits,
            static_cast<std::size_t>(payload+scratch_payload));
        receipt_.peak_integer_bits=std::max(receipt_.peak_integer_bits,bits);
    }
    static std::uint64_t hand_mask(Hand hand) {
        return (std::uint64_t{1}<<hand.first)|(std::uint64_t{1}<<hand.second);
    }
    void require_legacy_mode() {
        if (purpose_!=Purpose::legacy_contractions) {
            failed_=true;
            fail(ErrorCode::invalid_query,"operation is unavailable on ticket-only prepared owner");
        }
    }
    static std::size_t dense_pair_code(Hand hand) {
        const auto a=static_cast<std::size_t>(hand.first),b=static_cast<std::size_t>(hand.second);
        return a*(103-a)/2+(b-a-1);
    }
    std::uint64_t board_mask(std::span<const std::uint8_t> board,TerminalKind kind) const {
        const auto n=board.size();
        if ((n!=0 && n!=3 && n!=4 && n!=5) || (kind==TerminalKind::showdown && n!=5))
            fail(ErrorCode::invalid_query,"invalid prepared visible prefix length");
        if (n>=3 && !(board[0]<board[1] && board[1]<board[2]))
            fail(ErrorCode::invalid_query,"prepared flop must be canonical");
        std::uint64_t result=0;
        for (const auto c:board) {
            if (c>=52 || !(deck_mask_&(std::uint64_t{1}<<c)) || (result&(std::uint64_t{1}<<c)))
                fail(ErrorCode::invalid_query,"duplicate or foreign prepared board card");
            result|=std::uint64_t{1}<<c;
        }
        return result;
    }
    [[nodiscard]] bool fixed_joint_ticket_domain() const {
        constexpr std::array<std::uint8_t,9> cards{16,17,24,32,33,35,37,43,48};
        if (deck_.mode!=chance::DeckMode::reduced_proof || deck_.count!=cards.size() ||
            !std::equal(cards.begin(),cards.end(),deck_.cards.begin()) ||
            source_[0].size()!=2 || source_[1].size()!=2 || normalizer_!=29)
            return false;
        const auto hand_is=[](Hand hand,std::uint8_t a,std::uint8_t b) {
            return hand.first==a && hand.second==b;
        };
        return hand_is(source_[0][0].hand,43,48) && hand_is(source_[0][1].hand,32,43) &&
            hand_is(source_[1][0].hand,24,37) && hand_is(source_[1][1].hand,16,32) &&
            weights_[0][0]==1 && weights_[0][1]==6 &&
            weights_[1][0]==3 && weights_[1][1]==8;
    }
    [[nodiscard]] static std::uint64_t choose_small(std::size_t n,std::size_t k) noexcept {
        if (k>n) return 0;
        if (k==0 || k==n) return 1;
        if (k==1 || k+1==n) return n;
        if (k==2 || k+2==n) return n*(n-1)/2;
        return 0;
    }
    [[nodiscard]] std::array<std::uint8_t,5> unrank_joint_board(
            const std::array<Hand,2>& holdings,std::uint64_t rank) const {
        std::array<std::uint8_t,5> left{};
        std::size_t left_count=0;
        const auto private_mask=hand_mask(holdings[0])|hand_mask(holdings[1]);
        for (std::size_t i=0;i<deck_.count;++i) {
            const auto card=deck_.cards[i];
            if (!(private_mask&(std::uint64_t{1}<<card))) left[left_count++]=card;
        }
        if (left_count!=5) fail(ErrorCode::invalid_query,"joint ticket private pair leaves non-five board cards");
        auto flop_rank=rank/2;
        const auto tail=static_cast<std::size_t>(rank%2);
        std::array<std::uint8_t,3> flop{};
        std::size_t start=0;
        for (std::size_t position=0;position<3;++position) {
            bool selected=false;
            for (std::size_t index=start;index<left_count-(2-position);++index) {
                const auto count=choose_small(left_count-index-1,2-position);
                if (flop_rank<count) {
                    flop[position]=left[index]; start=index+1; selected=true; break;
                }
                flop_rank-=count;
            }
            if (!selected) fail(ErrorCode::invalid_query,"joint ticket flop unranking incomplete");
        }
        std::array<std::uint8_t,2> rest{};
        std::size_t rest_count=0;
        for (std::size_t i=0;i<left_count;++i)
            if (left[i]!=flop[0] && left[i]!=flop[1] && left[i]!=flop[2]) rest[rest_count++]=left[i];
        if (rest_count!=2 || tail>1) fail(ErrorCode::invalid_query,"joint ticket board suffix invalid");
        return {flop[0],flop[1],flop[2],rest[tail],rest[1-tail]};
    }
    void require_active_joint_certificate(const JointTicketCertificate& certificate) {
        if (failed_ || !active_joint_ticket_ || certificate.owner_!=this ||
            certificate.generation_!=joint_ticket_generation_) {
            failed_=true;
            fail(ErrorCode::invalid_query,"joint ticket certificate is stale or foreign");
        }
    }
    std::uint64_t divisor(std::size_t n) const {
        if (n==0) return 1;
        const auto a=deck_.count-4;
        const auto flop=static_cast<std::uint64_t>(a*(a-1)*(a-2)/6);
        if (n==3) return flop;
        if (n==4) return flop*(deck_.count-7);
        return flop*(deck_.count-7)*(deck_.count-8);
    }
    static void bucket_add(Bucket& b,Hand hand,const Integer& value) {
        b.total+=value; b.cards[hand.first]+=value; b.cards[hand.second]+=value;
    }
    static Integer compatible(const Bucket& b,Hand hand,const Integer& same) {
        return b.total-b.cards[hand.first]-b.cards[hand.second]+same;
    }
    Integer ticket_compatible(Hand hand) const {
        const auto other=ticket_->opponent[dense_pair_code(hand)];
        const Integer same=other==std::numeric_limits<std::uint16_t>::max() ? Integer(0) :
            Integer(ticket_->rows[1][other].value);
        const Integer result=compatible(ticket_->bucket,hand,same);
        if (result<0 || width(result)>75)
            fail(ErrorCode::integer_bit_limit,"ticket compatible mass width exceeded");
        return result;
    }
    std::array<std::uint8_t,5> unrank_weighted_joint_board(
            const std::array<Hand,2>& holdings,std::uint64_t rank) const {
        std::array<std::uint8_t,48> left{};
        const auto blocked=hand_mask(holdings[0])|hand_mask(holdings[1]);
        std::size_t count=0;
        for (std::size_t i=0;i<deck_.count;++i)
            if (!(blocked&(std::uint64_t{1}<<deck_.cards[i]))) {
                if (count>=left.size()) fail(ErrorCode::invalid_query,"ticket remaining-card bound");
                left[count++]=deck_.cards[i];
            }
        if (count!=deck_.count-4 || count<5) fail(ErrorCode::invalid_query,"ticket private support");
        const auto tails=(count-3)*(count-4);
        auto flop_rank=rank/tails;
        const auto tail_rank=static_cast<std::size_t>(rank%tails);
        std::array<std::uint8_t,3> flop{};
        std::size_t start=0;
        for (std::size_t position=0;position<3;++position) {
            bool selected=false;
            for (std::size_t index=start;index<count-(2-position);++index) {
                const auto ways=choose_small(count-index-1,2-position);
                if (flop_rank<ways) {
                    flop[position]=left[index];start=index+1;selected=true;break;
                }
                flop_rank-=ways;
            }
            if (!selected) fail(ErrorCode::invalid_query,"weighted flop unranking exhausted");
        }
        std::array<std::uint8_t,45> rest{};
        std::size_t remaining=0;
        for (std::size_t i=0;i<count;++i)
            if (left[i]!=flop[0] && left[i]!=flop[1] && left[i]!=flop[2]) {
                if (remaining>=rest.size()) fail(ErrorCode::invalid_query,"ticket suffix-card bound");
                rest[remaining++]=left[i];
            }
        if (remaining!=count-3) fail(ErrorCode::invalid_query,"weighted board suffix inventory");
        const auto turn=tail_rank/(remaining-1);
        const auto river_rank=tail_rank%(remaining-1);
        const auto river=river_rank+(river_rank>=turn ? 1 : 0);
        if (turn>=remaining || river>=remaining || turn==river)
            fail(ErrorCode::invalid_query,"weighted board suffix indices");
        return {flop[0],flop[1],flop[2],rest[turn],rest[river]};
    }
    template<class Callback>
    void with_weighted_joint_ticket(std::uint64_t private_ticket,std::uint64_t board_rank,Callback&& callback) {
        try {
            if (!ticket_ || private_ticket>=normalizer_ || board_rank>=divisor(5))
                fail(ErrorCode::invalid_query,"weighted joint selector outside admitted support");
            if (joint_ticket_generation_==std::numeric_limits<std::uint64_t>::max() ||
                receipt_.joint_ticket_queries==std::numeric_limits<std::size_t>::max() ||
                receipt_.rank_calls>std::numeric_limits<std::size_t>::max()-2)
                fail(ErrorCode::invalid_query,"weighted joint receipt exhausted");
            const auto counts=declared_hand_counts();
            const auto work=weighted_joint_ticket_work_bound(counts[0],counts[1]);
            admit(0,0,weighted_joint_ticket_entries_bound(),weighted_joint_ticket_payload_bound(),150);
            charge(work,receipt_.joint_ticket_work);
            receipt_.joint_ticket_setup_work=add(receipt_.joint_ticket_setup_work,256);
            receipt_.joint_ticket_decode_work=add(receipt_.joint_ticket_decode_work,work-12'288);
            receipt_.joint_ticket_board_work=add(receipt_.joint_ticket_board_work,3'840);
            receipt_.joint_ticket_rank_work=add(receipt_.joint_ticket_rank_work,8'192);
            ++receipt_.joint_ticket_queries;
            // upper_bound preserves repeated prefixes and original input IDs.
            std::size_t lower=0,upper=ticket_->cdf.size();
            while (lower<upper) {
                const auto middle=lower+(upper-lower)/2;
                if (private_ticket<ticket_->cdf[middle]) upper=middle;
                else lower=middle+1;
            }
            if (lower>=counts[0]) fail(ErrorCode::invalid_query,"weighted own CDF exhausted");
            const auto& own=ticket_->rows[0][lower];
            auto opposite_ticket=(private_ticket-(lower ? ticket_->cdf[lower-1] : 0))/own.value;
            std::size_t other=missing;
            const auto own_mask=hand_mask(own.hand);
            for (std::size_t j=0;j<counts[1];++j) {
                const auto& row=ticket_->rows[1][j];
                if (!(own_mask&hand_mask(row.hand))) {
                    if (opposite_ticket<row.value) {other=j;break;}
                    opposite_ticket-=row.value;
                }
            }
            if (other==missing) fail(ErrorCode::invalid_query,"weighted opponent CDF exhausted");
            ++receipt_.joint_ticket_decodes;
            const std::array<std::size_t,2> indices{lower,other};
            const std::array<Hand,2> hands{own.hand,ticket_->rows[1][other].hand};
            const auto board=unrank_weighted_joint_board(hands,board_rank);
            ++receipt_.joint_ticket_board_unranks;
            const std::array<std::uint8_t,7> first{hands[0].first,hands[0].second,
                board[0],board[1],board[2],board[3],board[4]};
            const std::array<std::uint8_t,7> second{hands[1].first,hands[1].second,
                board[0],board[1],board[2],board[3],board[4]};
            const auto rank0=detail::rank_seven(first),rank1=detail::rank_seven(second);
            const int sign=rank1<rank0 ? 1 : (rank0<rank1 ? -1 : 0);
            receipt_.rank_calls+=2;
            ++joint_ticket_generation_;active_joint_ticket_=true;
            JointTicketCertificate certificate(this,joint_ticket_generation_,private_ticket,board_rank,indices,hands,board,sign);
            std::invoke(std::forward<Callback>(callback),static_cast<const JointTicketCertificate&>(certificate));
            if (failed_ || !active_joint_ticket_ || joint_ticket_generation_!=certificate.generation_)
                fail(ErrorCode::invalid_query,"weighted joint callback invalidated certificate");
            active_joint_ticket_=false;
        } catch (...) {active_joint_ticket_=false;failed_=true;throw;}
    }
    // Heap sort has explicit O(n log n) comparison/move bounds; indices retain
    // original row identity, including all unblocked zero-reach holdings.
    static void sort_order(Plane& plane,std::size_t p) {
        auto& order=plane.order[p]; const auto& ranks=plane.ranks[p];
        const auto less=[&](std::size_t a,std::size_t b) {
            return ranks[a]==ranks[b] ? a<b : ranks[a]<ranks[b];
        };
        std::make_heap(order.begin(),order.end(),less);
        std::sort_heap(order.begin(),order.end(),less);
    }
    static void validate_index_capacity(std::size_t capacity) {
        if (!capacity || capacity>64)
            fail(ErrorCode::invalid_limits,"invalid sorted rank index capacity");
    }
    [[nodiscard]] std::size_t index_position(std::uint64_t key) const noexcept {
        std::size_t lower=0,upper=index_->size;
        while (lower<upper) {
            const auto middle=lower+(upper-lower)/2;
            if (index_->entries[middle].key<key) lower=middle+1;
            else upper=middle;
        }
        return lower;
    }
    void publish_index(std::size_t slot,bool replacing,std::uint64_t previous,std::uint64_t key) {
        auto& index=*index_;
        if (replacing) {
            const auto old=index_position(previous);
            if (old>=index.size || index.entries[old].key!=previous || index.entries[old].slot!=slot)
                fail(ErrorCode::invalid_query,"sorted rank index lost its evicted plane");
            for (auto at=old+1;at<index.size;++at) index.entries[at-1]=index.entries[at];
            --index.size;
        }
        const auto position=index_position(key);
        if (index.size>=cache_.size() || (position<index.size && index.entries[position].key==key))
            fail(ErrorCode::invalid_query,"sorted rank index has a duplicate or excess plane");
        for (auto at=index.size;at>position;--at) index.entries[at]=index.entries[at-1];
        index.entries[position]={key,slot};
        ++index.size;
        ++index.updates;
    }
    std::size_t find_plane(std::span<const std::uint8_t> board,std::uint64_t blocked) {
        const auto matches=[&](std::size_t i) {
            if (rank_cache_key_==RankCacheKey::board_set) {
                charge(board_set_probe_work,receipt_.cache_lookup_work);
                return cache_[i].valid && std::bit_cast<std::uint64_t>(cache_[i].board_key)==blocked;
            }
            // One valid flag plus all five ordered public-card comparisons.
            charge(6,receipt_.cache_lookup_work);
            return cache_[i].valid && std::equal(board.begin(),board.end(),cache_[i].board_key.begin());
        };
        if (recent_!=missing && matches(recent_)) return recent_;
        if (index_) {
            // Reserve every possible binary-search probe and final slot check
            // before reading the index. A recent hit bypasses this reservation.
            const auto work=sorted_lookup_work(cache_.size())-board_set_probe_work;
            charge(work,receipt_.cache_lookup_work);
            index_->lookup_work+=work;
            ++index_->searches;
            const auto position=index_position(blocked);
            if (position==index_->size || index_->entries[position].key!=blocked) return missing;
            const auto slot=index_->entries[position].slot;
            if (slot>=cache_.size() || !cache_[slot].valid ||
                std::bit_cast<std::uint64_t>(cache_[slot].board_key)!=blocked)
                fail(ErrorCode::invalid_query,"sorted rank index returned a foreign plane");
            return slot;
        }
        for (std::size_t i=0;i<cache_.size();++i)
            if (i!=recent_ && matches(i)) return i;
        return missing;
    }
    std::size_t replacement() const {
        std::size_t oldest=0;
        for (std::size_t i=0;i<cache_.size();++i) {
            if (!cache_[i].valid) return i;
            if (cache_[i].stamp<cache_[oldest].stamp) oldest=i;
        }
        return oldest;
    }
    void fill_plane(std::size_t slot,std::span<const std::uint8_t> board,std::uint64_t blocked) {
        auto& plane=cache_[slot];
        const bool replacing=plane.valid;
        const auto previous=std::bit_cast<std::uint64_t>(plane.board_key);
        if (replacing && !index_) ++receipt_.cache_evictions;
        if (rank_cache_key_==RankCacheKey::board_set)
            plane.board_key=std::bit_cast<decltype(plane.board_key)>(blocked);
        else std::copy(board.begin(),board.end(),plane.board_key.begin());
        for (std::size_t p=0;p<2;++p) {
            const auto n=source_[p].size();
            plane.ranks[p].resize(n); plane.unblocked[p].resize(n);
            plane.order[p].clear(); plane.order[p].reserve(n);
            for (std::size_t i=0;i<n;++i) {
                const bool live=(masks_[p][i]&blocked)==0;
                plane.unblocked[p][i]=static_cast<unsigned char>(live);
                if (!live) continue;
                const auto hand=source_[p][i].hand;
                const std::array<std::uint8_t,7> cards{hand.first,hand.second,
                    board[0],board[1],board[2],board[3],board[4]};
                plane.ranks[p][i]=detail::rank_seven(cards);
                ++receipt_.rank_calls; plane.order[p].push_back(i);
            }
            sort_order(plane,p);
        }
        plane.valid=true;
        if (index_) {
            // All allocations and ranking have succeeded. Publication consists
            // only of the precharged bounded searches and POD shifts.
            publish_index(slot,replacing,previous,blocked);
            if (replacing) ++receipt_.cache_evictions;
        }
        ++receipt_.cache_misses;
    }
    std::size_t inspect_reach(const Integer& reach,std::size_t exponent) {
        charge(4,receipt_.input_work);
        const auto bits=width(reach);
        if (bits>limits_.max_integer_bits)
            fail(ErrorCode::integer_bit_limit,"prepared reach numerator width exceeded");
        charge(2*words(bits),receipt_.input_work);
        if (reach<0 || bits>exponent+1 ||
            (bits==exponent+1 && reach!=0 &&
             static_cast<std::size_t>(boost::multiprecision::lsb(reach))!=exponent))
            fail(ErrorCode::invalid_query,"prepared reach must be in [0,2^e]");
        return bits;
    }
    void prepare_family(std::array<ReachInput,2> input,WeightedFamily& family) {
        family.entries=24+2*total_hands();
        std::uint64_t products=0;
        for (std::size_t seat=0;seat<2;++seat) {
            const auto [reach,exponent]=input[seat];
            if (reach.size()!=source_[seat].size())
                fail(ErrorCode::invalid_query,"prepared family reach length mismatch");
            if (exponent>=limits_.max_integer_bits)
                fail(ErrorCode::integer_bit_limit,"prepared family exponent exceeded");
            charge(12+8*reach.size(),receipt_.input_work);
            family.max_bits=std::max(family.max_bits,exponent+1);
            for (std::size_t row=0;row<reach.size();++row) {
                const auto bits=inspect_reach(reach[row],exponent);
                if (!bits) continue;
                const auto weighted_bits=weight_bits_[seat][row]+bits;
                family.max_bits=std::max(family.max_bits,weighted_bits);
                family.payload=static_cast<std::size_t>(add(family.payload,weighted_bits));
                products=add(products,multiply_cost(weight_bits_[seat][row],bits));
            }
        }
        charge(products,receipt_.contraction_work);
        admit(0,0,family.entries,family.payload,family.max_bits);
        for (std::size_t seat=0;seat<2;++seat) {
            const auto [reach,exponent]=input[seat];
            auto& lane=family.lanes[seat];
            lane.exponent=exponent;
            if (reach.size()<=lane.inline_masses.size()) {
                lane.masses=std::span(lane.inline_masses).first(reach.size());
            } else {
                lane.wide_masses.resize(reach.size());
                lane.masses=lane.wide_masses;
            }
            for (std::size_t row=0;row<reach.size();++row) {
                const auto bits=width(reach[row]);
                if (bits) lane.masses[row]={weights_[seat][row]*reach[row],weight_bits_[seat][row]+bits};
            }
        }
    }

    template<bool Reuse=false>
    ContractionScale contract(std::size_t player,std::span<const std::uint8_t> prefix,TerminalKind kind,
                              std::span<const Integer> reach,std::size_t exponent,
                              std::span<Integer> output,std::vector<Integer>* owning_output) {
        charge(12,receipt_.input_work);
        if (player>1 || (kind!=TerminalKind::fold && kind!=TerminalKind::showdown))
            fail(ErrorCode::invalid_query,"invalid prepared player or terminal kind");
        const auto opp=1-player;
        std::span<const WeightedMass> prepared;
        if constexpr (Reuse) {
            const auto& lane=active_family_->lanes[opp];
            prepared=lane.masses;
            exponent=lane.exponent;
        } else if (reach.size()!=source_[opp].size()) {
            fail(ErrorCode::invalid_query,"prepared reach length mismatch");
        }
        if (!owning_output) {
            if (output.size()!=source_[player].size())
                fail(ErrorCode::invalid_query,"prepared output length mismatch");
            const std::less<const Integer*> before;
            if (before(output.data(),reach.data()+reach.size()) &&
                before(reach.data(),output.data()+output.size()))
                fail(ErrorCode::invalid_query,"prepared reach and output overlap");
        }
        // 2^e is never constructed. Its potential e+1 width is admitted first.
        if (exponent>=limits_.max_integer_bits)
            fail(ErrorCode::integer_bit_limit,"prepared reach exponent exceeded");
        charge(6+prefix.size(),receipt_.input_work);
        const auto blocked=board_mask(prefix,kind);
        std::size_t active=0,own_live=0,max_weighted_bits=0;
        std::uint64_t products=0;
        if constexpr (Reuse) {
            charge(2*prepared.size(),receipt_.input_work);
            for (std::size_t j=0;j<prepared.size();++j)
                if (prepared[j].bits && !(masks_[opp][j]&blocked)) {
                    ++active;
                    max_weighted_bits=std::max(max_weighted_bits,prepared[j].bits);
                }
        } else {
            for (std::size_t j=0;j<reach.size();++j) {
                const auto bits=inspect_reach(reach[j],exponent);
                if (bits && !(masks_[opp][j]&blocked)) {
                    ++active;
                    max_weighted_bits=std::max(max_weighted_bits,weight_bits_[opp][j]+bits);
                    products=add(products,multiply_cost(weight_bits_[opp][j],bits));
                }
            }
        }
        for (const auto mask:masks_[player]) if (!(mask&blocked)) ++own_live;
        charge(2*source_[player].size(),receipt_.input_work);
        const bool zero=active==0 || own_live==0;
        const auto bucket_bits=zero ? std::size_t{1} : max_weighted_bits+lg(active)+4;
        const auto output_bits=zero ? std::size_t{1} : max_weight_bits_[player]+bucket_bits;
        const auto peak_bits=std::max({output_bits,bucket_bits,exponent+1});
        if (peak_bits>limits_.max_integer_bits)
            fail(ErrorCode::integer_bit_limit,"prepared contraction intermediate width exceeded");
        std::size_t slot=missing,cache_add=0;
        std::uint64_t rank_work=0,sort_work=0,cache_work=0,index_work=0;
        if (kind==TerminalKind::showdown) {
            slot=find_plane(prefix,blocked);
            if (slot==missing) {
                // LRU search, plane metadata/copies/zero initialization are
                // separate from rank evaluation and sort comparisons/moves.
                charge(4*cache_.size(),receipt_.cache_lookup_work);
                slot=replacement();
                if (!cache_[slot].valid) cache_add=8*total_hands();
                std::size_t all_live=0;
                for (const auto& side:masks_) for (const auto mask:side) if (!(mask&blocked)) ++all_live;
                // rank_seven: fixed 7-card, 15-rank, 4-suit loops. 4096
                // scalar units/rank conservatively cover every nested branch.
                rank_work=mul(4096,all_live);
                for (std::size_t p=0;p<2;++p)
                    sort_work=add(sort_work,mul(64*source_[p].size(),1+lg(source_[p].size())));
                cache_work=16+12*total_hands();
                if (index_) {
                    index_work=index_update_work(cache_.size());
                    cache_work=add(cache_work,index_work);
                }
            }
        }
        // Each live opposite row is inserted into all once, lower at most
        // once and equal at most once. Each own showdown row computes three
        // compatible masses (9 adds), high (2), signed delta (1), then one
        // own-weight product. Fold uses one compatible mass (3 adds).
        auto dynamic=static_cast<std::uint64_t>(source_[opp].size()+source_[player].size()+8);
        std::size_t scratch=source_[player].size()+16;
        std::uint64_t scratch_payload=mul(source_[player].size()+8,output_bits);
        const bool sparse=contraction_kernel_==ContractionKernel::sparse_pairs;
        if (!zero && sparse) {
            dynamic=sparse_pairs_dynamic_cost(source_[player].size(),source_[opp].size(),own_live,active,
                products,bucket_bits,output_bits,max_weight_bits_[player],kind);
            const auto temporary=sparse_pairs_scratch(source_[player].size(),active,
                max_weighted_bits,bucket_bits,output_bits);
            scratch=temporary.scratch_entries;
            scratch_payload=temporary.scratch_payload_bits;
        } else if (!zero) {
            const auto buckets=kind==TerminalKind::fold ? std::size_t{1} : 2+own_live;
            dynamic=add(dynamic,products);
            dynamic=add(dynamic,mul(53,buckets)); // cpp_int zero construction/reset
            dynamic=add(dynamic,mul((kind==TerminalKind::fold ? 3 : 9)*active,add_cost(bucket_bits)));
            for (std::size_t i=0;i<source_[player].size();++i) if (!(masks_[player][i]&blocked)) {
                dynamic=add(dynamic,mul(kind==TerminalKind::fold ? 3 : 12,add_cost(bucket_bits)));
                dynamic=add(dynamic,multiply_cost(weight_bits_[player][i],bucket_bits));
                dynamic=add(dynamic,copy_cost(output_bits)+2*words(bucket_bits));
            }
            dynamic=add(dynamic,32*total_hands()); // bounded rank-byte/index/zero comparisons
            scratch+=source_[opp].size()+159; // at most three simultaneous buckets
            scratch_payload=add(scratch_payload,mul(source_[opp].size(),max_weighted_bits));
            scratch_payload=add(scratch_payload,mul(159+8,bucket_bits));
        }
        // Stage all allocation and the complete query ledger before entering
        // arrays/ranking. No per-call payoff/proposal/general denominator or
        // generic maximum-width square is charged or computed here.
        if (cache_work) scratch+=128+2*lg(total_hands()); // ranker/heap scalar frames
        const auto work=add(dynamic,add(cache_work,add(rank_work,sort_work)));
        if (work>limits_.max_modeled_work-receipt_.modeled_work)
            fail(ErrorCode::modeled_work_limit,"prepared query work admission exceeded");
        if constexpr (Reuse) {
            scratch+=active_family_->entries;
            scratch_payload=add(scratch_payload,active_family_->payload);
        }
        admit(cache_add,0,scratch,static_cast<std::size_t>(scratch_payload),peak_bits);
        charge(dynamic,receipt_.contraction_work);
        charge(cache_work,receipt_.cache_lookup_work);
        if (index_) index_->update_work+=index_work;
        charge(rank_work,receipt_.rank_work); charge(sort_work,receipt_.sort_work);
        ++receipt_.query_array_admissions;
        if (kind==TerminalKind::showdown) {
            if (!rank_work && !sort_work && !cache_work) ++receipt_.cache_hits;
            else fill_plane(slot,prefix,blocked);
            cache_[slot].stamp=++clock_; recent_=slot;
        }
        const ContractionScale scale{divisor(prefix.size()),exponent};
        if (owning_output) {
            owning_output->resize(source_[player].size());
            output=*owning_output;
        } else {
            for (auto& numerator:output) numerator=0;
        }
        if (zero) { ++receipt_.completed_contractions; return scale; }
        if (sparse) {
            std::array<std::size_t,2> rows{};
            std::conditional_t<Reuse,std::array<const Integer*,2>,std::array<Integer,2>> masses{};
            std::size_t used=0;
            for (std::size_t j=0;j<source_[opp].size();++j) {
                if (masks_[opp][j]&blocked) continue;
                if constexpr (Reuse) {
                    if (!prepared[j].bits) continue;
                    masses[used]=&prepared[j].value;
                } else {
                    if (reach[j]==0) continue;
                    masses[used]=weights_[opp][j]*reach[j];
                }
                rows[used++]=j;
            }
            const auto mass_at=[&](std::size_t index)->const Integer& {
                if constexpr (Reuse) return *masses[index];
                else return masses[index];
            };
            const auto live=std::span(rows).first(used);
            if (kind==TerminalKind::fold) {
                for (std::size_t i=0;i<source_[player].size();++i) if (!(masks_[player][i]&blocked)) {
                    Integer mass=0;
                    for (std::size_t j=0;j<live.size();++j)
                        if (!(masks_[player][i]&masks_[opp][live[j]])) mass+=mass_at(j);
                    output[i]=weights_[player][i]*mass;
                }
            } else {
                const auto& plane=cache_[slot];
                for (std::size_t i=0;i<source_[player].size();++i) if (!(masks_[player][i]&blocked)) {
                    Integer signed_mass=0;
                    const auto own_rank=plane.ranks[player][i];
                    for (std::size_t j=0;j<live.size();++j) {
                        if (masks_[player][i]&masks_[opp][live[j]]) continue;
                        const auto other_rank=plane.ranks[opp][live[j]];
                        if (other_rank<own_rank) signed_mass+=mass_at(j);
                        else if (own_rank<other_rank) signed_mass-=mass_at(j);
                    }
                    output[i]=weights_[player][i]*signed_mass;
                }
            }
            receipt_.sparse_pair_visits=add(receipt_.sparse_pair_visits,mul(own_live,active));
            ++receipt_.completed_contractions;
            return scale;
        }
        std::vector<Integer> weighted;
        if constexpr (!Reuse) weighted.resize(source_[opp].size());
        const auto mass_at=[&](std::size_t j)->const Integer& {
            if constexpr (Reuse) return prepared[j].value;
            else return weighted[j];
        };
        Bucket all;
        for (std::size_t j=0;j<source_[opp].size();++j) {
            if (masks_[opp][j]&blocked) continue;
            if constexpr (Reuse) {
                if (!prepared[j].bits) continue;
            } else {
                if (reach[j]==0) continue;
                weighted[j]=weights_[opp][j]*reach[j];
            }
            bucket_add(all,source_[opp][j].hand,mass_at(j));
        }
        const Integer zero_mass=0;
        const auto same_at=[&](std::size_t i)->const Integer& {
            const auto j=same_[player][i];
            return j==missing || (Reuse && (masks_[opp][j]&blocked)) ? zero_mass : mass_at(j);
        };
        if (kind==TerminalKind::fold) {
            for (std::size_t i=0;i<source_[player].size();++i) if (!(masks_[player][i]&blocked))
                output[i]=weights_[player][i]*compatible(all,source_[player][i].hand,same_at(i));
        } else {
            const auto& plane=cache_[slot]; const auto& own=plane.order[player];
            const auto& opposite=plane.order[opp];
            Bucket lower; std::size_t pos=0,i=0;
            while (i<own.size()) {
                const auto rank=plane.ranks[player][own[i]];
                while (pos<opposite.size() && plane.ranks[opp][opposite[pos]]<rank) {
                    const auto j=opposite[pos++]; if (mass_at(j)!=0) bucket_add(lower,source_[opp][j].hand,mass_at(j));
                }
                Bucket equal; auto end=pos;
                while (end<opposite.size() && plane.ranks[opp][opposite[end]]==rank) {
                    const auto j=opposite[end++]; if (mass_at(j)!=0) bucket_add(equal,source_[opp][j].hand,mass_at(j));
                }
                while (i<own.size() && plane.ranks[player][own[i]]==rank) {
                    const auto row=own[i++]; const auto hand=source_[player][row].hand;
                    const auto j=same_[player][row];
                    const auto& same=same_at(row);
                    const auto& lo_same=j!=missing && plane.ranks[opp][j]<rank ? same : zero_mass;
                    const auto& eq_same=j!=missing && plane.ranks[opp][j]==rank ? same : zero_mass;
                    const Integer lo=compatible(lower,hand,lo_same);
                    const Integer hi=compatible(all,hand,same)-lo-compatible(equal,hand,eq_same);
                    if (hi<0) fail(ErrorCode::invalid_query,"negative prepared compatible mass");
                    output[row]=weights_[player][row]*(lo-hi);
                }
                while (pos<end) {
                    const auto j=opposite[pos++]; if (mass_at(j)!=0) bucket_add(lower,source_[opp][j].hand,mass_at(j));
                }
            }
        }
        ++receipt_.completed_contractions; return scale;
    }
public:
    static constexpr std::uint64_t board_set_probe_work=2;
    [[nodiscard]] static std::uint64_t sorted_lookup_work(std::size_t capacity) {
        validate_index_capacity(capacity);
        return add(6,mul(8,std::bit_width(capacity)));
    }
    [[nodiscard]] static std::uint64_t index_update_work(std::size_t capacity) {
        validate_index_capacity(capacity);
        return add(add(mul(8,capacity),mul(16,std::bit_width(capacity))),32);
    }
    [[nodiscard]] static std::uint64_t index_setup_work(std::size_t capacity) {
        validate_index_capacity(capacity);
        return add(mul(4,capacity),16);
    }
    [[nodiscard]] static std::size_t index_storage_entries(std::size_t capacity) {
        validate_index_capacity(capacity);
        return static_cast<std::size_t>(add(index_fixed_entries,mul(index_entry_words,capacity)));
    }
    // Charges every live pair for blocker/rank checks and a possible signed
    // accumulation, plus the caller's summed weighted-product bound, one
    // own-weight multiply per live own row, and output initialization.
    [[nodiscard]] static std::uint64_t sparse_pairs_dynamic_cost(
            std::size_t own_rows,std::size_t opponent_rows,std::size_t own_live,std::size_t active,
            std::uint64_t weighted_product_work,std::size_t signed_mass_bits,
            std::size_t output_bits,std::size_t max_own_weight_bits,TerminalKind kind) {
        if (kind!=TerminalKind::fold && kind!=TerminalKind::showdown)
            fail(ErrorCode::invalid_query,"invalid sparse terminal kind");
        if (own_rows>2 || opponent_rows>2 || own_live>own_rows || active>opponent_rows ||
            !signed_mass_bits || !output_bits || signed_mass_bits>65536 || output_bits>65536 ||
            max_own_weight_bits>65536)
            fail(ErrorCode::invalid_query,"invalid sparse cost dimensions");
        auto work=add(add(own_rows,opponent_rows),8);
        work=add(work,weighted_product_work);
        const auto pairs=mul(own_live,active);
        work=add(work,mul(pairs,kind==TerminalKind::showdown?16:8));
        work=add(work,mul(pairs,add_cost(signed_mass_bits)));
        work=add(work,mul(own_live,multiply_cost(max_own_weight_bits,signed_mass_bits)));
        work=add(work,mul(own_rows,copy_cost(output_bits)+2));
        return work;
    }
private:
    // Bound the output, fixed two-row scratch, live operands and temporaries.
    [[nodiscard]] static SparsePairCost sparse_pairs_scratch(
            std::size_t own_rows,std::size_t active,std::size_t max_weighted_bits,
            std::size_t signed_mass_bits,std::size_t output_bits) {
        const auto bits=add(add(mul(add(own_rows,4),output_bits),mul(active,max_weighted_bits)),
            mul(4,signed_mass_bits));
        return {own_rows+18,bits};
    }
public:
    [[nodiscard]] static constexpr std::uint64_t joint_ticket_work_bound() noexcept {
        return joint_ticket_max_work;
    }
    [[nodiscard]] static constexpr std::size_t joint_ticket_entries_bound() noexcept {
        return joint_ticket_max_entries;
    }
    [[nodiscard]] static constexpr std::size_t joint_ticket_payload_bound() noexcept {
        return joint_ticket_max_payload_bits;
    }
    [[nodiscard]] static constexpr std::uint64_t weighted_joint_ticket_work_bound(
            std::size_t own_rows,std::size_t opponent_rows) noexcept {
        return 12'288+64*opponent_rows+256*(own_rows ? std::bit_width(own_rows) : 0);
    }
    [[nodiscard]] static constexpr std::uint64_t weighted_joint_setup_work_bound(
            std::size_t own_rows,std::size_t opponent_rows) noexcept {
        // Per row: snapshot/validation+three decode passes, <=256 fixed128
        // Euclid steps at <=32 word operations each, conversion/bucket/CDF
        // passes, plus a 64-op margin. Fixed term covers two map clears,
        // 53 bucket cells, deck scans and owner scalar initialization.
        return 65'536+16'384*(own_rows+opponent_rows);
    }
    [[nodiscard]] static constexpr std::size_t weighted_joint_owner_entries_bound(
            std::size_t own_rows,std::size_t opponent_rows) noexcept {
        // Three logical entries per source row, same as legacy snapshot;
        // metadata/empty legacy descriptors256, dense map1326, own CDFH0,
        // conservative four descriptors per persistent cpp_int bucket cell.
        return 3*(own_rows+opponent_rows)+256+1326+own_rows+4*53;
    }
    [[nodiscard]] static constexpr std::size_t weighted_joint_owner_payload_bound(
            std::size_t own_rows,std::size_t opponent_rows) noexcept {
        return 80*(own_rows+opponent_rows)+64*own_rows+16*1326+53*75+8'192;
    }
    [[nodiscard]] static constexpr std::size_t weighted_joint_ticket_entries_bound() noexcept { return 256; }
    [[nodiscard]] static constexpr std::size_t weighted_joint_ticket_payload_bound() noexcept { return 8'192; }
    PreparedPublicChance(std::span<const WeightedHand> sb,std::span<const WeightedHand> bb,
                         DeckDefinition deck=DeckDefinition::full52(),Limits limits={},
                         std::size_t cache_capacity=64,RankCacheKey rank_cache_key=RankCacheKey::ordered_prefix,
                         ContractionKernel contraction_kernel=ContractionKernel::blocker_buckets,
                         RankCacheIndex cache_index=RankCacheIndex::linear)
        :limits_(limits),deck_(deck),rank_cache_key_(rank_cache_key),contraction_kernel_(contraction_kernel) {
        if (!limits.max_hands_per_side || limits.max_hands_per_side>1326 ||
            !limits.max_integer_bits || limits.max_integer_bits>65536 ||
            !limits.max_modeled_work || limits.max_modeled_work>500'000'000 ||
            !limits.max_storage_entries || limits.max_storage_entries>2'000'000 ||
            !limits.max_integer_payload_bits || limits.max_integer_payload_bits>(std::size_t{1}<<30) ||
            !cache_capacity || cache_capacity>64 ||
            (contraction_kernel_!=ContractionKernel::blocker_buckets &&
             contraction_kernel_!=ContractionKernel::sparse_pairs) ||
            (contraction_kernel_==ContractionKernel::sparse_pairs && limits.max_hands_per_side>2) ||
            (rank_cache_key_!=RankCacheKey::ordered_prefix && rank_cache_key_!=RankCacheKey::board_set) ||
            (cache_index!=RankCacheIndex::linear && cache_index!=RankCacheIndex::sorted_board_set) ||
            (cache_index==RankCacheIndex::sorted_board_set && rank_cache_key_!=RankCacheKey::board_set))
            fail(ErrorCode::invalid_limits,"invalid prepared reduce-only limits");
        charge(16,receipt_.setup_work);
        if (sb.empty() || bb.empty() || sb.size()>limits.max_hands_per_side || bb.size()>limits.max_hands_per_side)
            fail(ErrorCode::invalid_input,"invalid prepared range dimensions");
        const auto h=sb.size()+bb.size();
        charge(6*h,receipt_.setup_work); // bounded immutable input snapshot
        admit(3*h+64,0,0,0,1);
        source_[0].assign(sb.begin(),sb.end()); source_[1].assign(bb.begin(),bb.end());
        auto remaining=limits;
        if (receipt_.modeled_work>=limits.max_modeled_work || receipt_.retained_entries>=limits.max_storage_entries)
            fail(ErrorCode::modeled_work_limit,"prepared prior allowance exhausted");
        remaining.max_modeled_work-=receipt_.modeled_work;
        remaining.max_storage_entries-=receipt_.retained_entries;
        prior_=std::make_unique<const chance::PublicChanceKernel>(source_[0],source_[1],deck_,remaining);
        const auto& previous=prior_->receipt();
        charge(previous.modeled_work,receipt_.prior_work);
        admit(previous.retained_entries,previous.setup_integer_payload_bits,
            previous.peak_scratch_entries,0,previous.peak_integer_bits);
        receipt_.peak_integer_payload_bits=std::max(receipt_.peak_integer_payload_bits,previous.peak_integer_payload_bits);
        for (std::size_t i=0;i<deck_.count;++i) deck_mask_|=std::uint64_t{1}<<deck_.cards[i];
        const auto exponents=prior_->weight_denominator_exponents();
        std::array<std::size_t,2> cancel{missing,missing};
        std::size_t raw_weight_bits=1;
        charge(24*h+16,receipt_.setup_work); // two decode/width passes, deck scan
        for (std::size_t p=0;p<2;++p) for (const auto& row:source_[p]) {
            const auto d=detail::decode_parts(row.binary64_weight_bits,false,false,"validated prepared weight");
            const auto shift=d.exponent+exponents[p];
            cancel[p]=std::min(cancel[p],static_cast<std::size_t>(std::countr_zero(d.significand)+shift));
            raw_weight_bits=std::max(raw_weight_bits,static_cast<std::size_t>(std::bit_width(d.significand)+shift));
        }
        const auto original_bits=width(prior_->normalizer_integer());
        const auto removal=cancel[0]+cancel[1];
        if (removal>=original_bits) fail(ErrorCode::invalid_query,"invalid normalized prior width");
        const auto normalizer_bits=original_bits-removal;
        std::uint64_t weight_payload=normalizer_bits;
        for (std::size_t p=0;p<2;++p) for (const auto& row:source_[p]) {
            const auto d=detail::decode_parts(row.binary64_weight_bits,false,false,"validated prepared weight");
            const auto bits=static_cast<std::size_t>(std::bit_width(d.significand)+d.exponent+exponents[p])-cancel[p];
            max_weight_bits_[p]=std::max(max_weight_bits_[p],bits);
            weight_payload=add(weight_payload,bits);
        }
        const auto setup_work=add(6*sb.size()*bb.size(),
            add(mul(6*h,copy_cost(raw_weight_bits)),4*words(original_bits)+copy_cost(original_bits)));
        charge(setup_work,receipt_.setup_work);
        const bool indexed=cache_index==RankCacheIndex::sorted_board_set;
        if (indexed) charge(index_setup_work(cache_capacity),receipt_.setup_work);
        const auto index_entries=indexed?index_storage_entries(cache_capacity):0;
        admit(4*h+16*cache_capacity+32+index_entries,static_cast<std::size_t>(weight_payload),16,
            static_cast<std::size_t>(mul(4,std::max(original_bits,raw_weight_bits))),
            std::max(original_bits,raw_weight_bits));
        if (static_cast<std::size_t>(boost::multiprecision::lsb(prior_->normalizer_integer()))<removal)
            fail(ErrorCode::invalid_query,"prior normalizer is not exactly divisible");
        normalizer_=prior_->normalizer_integer()>>removal;
        for (std::size_t p=0;p<2;++p) {
            const auto n=source_[p].size();
            weights_[p].reserve(n); weight_bits_[p].reserve(n); masks_[p].reserve(n);
            same_[p].assign(n,missing);
            for (const auto& row:source_[p]) {
                const auto d=detail::decode_parts(row.binary64_weight_bits,false,false,"validated prepared weight");
                const auto shift=d.exponent+exponents[p]-static_cast<int>(cancel[p]);
                Integer value=d.significand;
                if (shift<0) value>>=static_cast<unsigned>(-shift); else value<<=static_cast<unsigned>(shift);
                weight_bits_[p].push_back(width(value)); weights_[p].push_back(std::move(value));
                masks_[p].push_back(hand_mask(row.hand));
            }
        }
        for (std::size_t i=0;i<source_[0].size();++i) for (std::size_t j=0;j<source_[1].size();++j)
            if (masks_[0][i]==masks_[1][j]) { same_[0][i]=j; same_[1][j]=i; }
        cache_.resize(cache_capacity);
        if (indexed) {
            index_=std::make_unique<RankIndex>();
            index_->entries=std::make_unique<IndexEntry[]>(cache_capacity);
            index_->setup_work=index_setup_work(cache_capacity);
        }
    }
    // Ticket-only owner. Its compact immutable rows preserve caller ordering,
    // while legacy contraction arrays and the PublicChanceKernel are absent.
    PreparedPublicChance(std::span<const WeightedHand> sb,std::span<const WeightedHand> bb,
                         Purpose purpose,DeckDefinition deck=DeckDefinition::full52(),Limits limits={})
        :limits_(limits),deck_(deck),rank_cache_key_(RankCacheKey::ordered_prefix),
         contraction_kernel_(ContractionKernel::blocker_buckets),purpose_(purpose) {
        if (purpose_!=Purpose::joint_tickets_v1 || !limits.max_hands_per_side ||
            limits.max_hands_per_side>1326 || !limits.max_integer_bits || limits.max_integer_bits>65536 ||
            !limits.max_modeled_work || limits.max_modeled_work>500'000'000 ||
            !limits.max_storage_entries || limits.max_storage_entries>2'000'000 ||
            !limits.max_integer_payload_bits || limits.max_integer_payload_bits>(std::size_t{1}<<30))
            fail(ErrorCode::invalid_limits,"invalid compact joint-ticket limits or purpose");
        if (sb.empty() || bb.empty() || sb.size()>limits.max_hands_per_side ||
            bb.size()>limits.max_hands_per_side)
            fail(ErrorCode::invalid_input,"invalid compact joint-ticket range dimensions");
        const bool full=deck_.mode==chance::DeckMode::full52 && deck_.count==52;
        constexpr std::array<std::uint8_t,9> proof_cards{16,17,24,32,33,35,37,43,48};
        const bool proof=deck_.mode==chance::DeckMode::reduced_proof && deck_.count==9 &&
            std::equal(proof_cards.begin(),proof_cards.end(),deck_.cards.begin());
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
        constexpr std::array<std::uint8_t,11> proof11_cards{0,1,16,17,24,32,33,35,37,43,48};
        const bool proof11=deck_.mode==chance::DeckMode::reduced_proof && deck_.count==proof11_cards.size() &&
            std::equal(proof11_cards.begin(),proof11_cards.end(),deck_.cards.begin());
        // The existing weighted selector/unranking owner meters the full52
        // maximum. A smaller named deck uses the identical fixed-array,
        // blocker-aware board unranking and exact independent rank path.
        if (!full && !proof && !proof11)
            fail(ErrorCode::invalid_input,"ticket owner requires full52 or the named fixed proof deck");
#else
        if (!full && !proof) fail(ErrorCode::invalid_input,"ticket owner requires full52 or the fixed PROOF9 deck");
#endif
        for (std::size_t i=0;i<deck_.count;++i) {
            const auto c=deck_.cards[i];
            if (c>=52 || (i && deck_.cards[i-1]>=c))
                fail(ErrorCode::invalid_input,"invalid canonical ticket deck");
            deck_mask_|=std::uint64_t{1}<<c;
        }

        const auto h=sb.size()+bb.size();
        const auto retained=weighted_joint_owner_entries_bound(sb.size(),bb.size());
        const auto payload=weighted_joint_owner_payload_bound(sb.size(),bb.size());
        charge(weighted_joint_setup_work_bound(sb.size(),bb.size()),receipt_.setup_work);
        // Constructor scratch includes fixed128 gcd/scalars and dense-map
        // reuse. Query has the same 256-entry/8192-bit ceiling. No allocation
        // precedes this complete retained+scratch admission.
        admit(retained,payload,joint_ticket_source_scratch,8'192,150);
        ticket_=std::make_unique<TicketState>();
        ticket_->opponent.assign(dense_pair_slots,std::numeric_limits<std::uint16_t>::max());
        const std::array<std::span<const WeightedHand>,2> input{sb,bb};
        for (std::size_t seat=0;seat<2;++seat) {
            auto& rows=ticket_->rows[seat];
            rows.reserve(input[seat].size());
            std::fill(ticket_->opponent.begin(),ticket_->opponent.end(),std::numeric_limits<std::uint16_t>::max());
            auto& minimum=ticket_->scale_power[seat];
            minimum=std::numeric_limits<int>::max();
            for (std::size_t i=0;i<input[seat].size();++i) {
                const auto& row=input[seat][i];
                if (row.hand.first>=row.hand.second || row.hand.second>=52 ||
                    !(deck_mask_&(std::uint64_t{1}<<row.hand.first)) ||
                    !(deck_mask_&(std::uint64_t{1}<<row.hand.second)))
                    fail(ErrorCode::invalid_input,"ticket holding must use canonical declared-deck cards");
                const auto code=dense_pair_code(row.hand);
                if (ticket_->opponent[code]!=std::numeric_limits<std::uint16_t>::max())
                    fail(ErrorCode::duplicate_hand,"duplicate ticket holding");
                ticket_->opponent[code]=static_cast<std::uint16_t>(i);
                const auto d=detail::decode_parts(row.binary64_weight_bits,false,false,"invalid positive ticket weight");
                const auto zeros=static_cast<int>(std::countr_zero(d.significand));
                minimum=std::min(minimum,d.exponent+zeros);
                rows.push_back({row.hand,row.binary64_weight_bits});
            }
            auto& common=ticket_->scale_gcd[seat];
            for (const auto& row:rows) {
                const auto d=detail::decode_parts(row.value,false,false,"invalid positive ticket weight");
                const auto zeros=static_cast<int>(std::countr_zero(d.significand));
                const auto shift=d.exponent+zeros-minimum;
                if (shift<0 || shift>=64)
                    fail(ErrorCode::integer_bit_limit,"normalized ticket weight cannot fit 64 bits");
                Fixed128 a=common,b=Fixed128(d.significand>>zeros)<<static_cast<unsigned>(shift);
                std::size_t steps=0;
                while (b!=0) {
                    if (++steps>256) fail(ErrorCode::modeled_work_limit,"fixed-width gcd iteration bound");
                    const Fixed128 remainder=a%b; a=b; b=remainder;
                }
                common=a;
            }
            if (common==0) fail(ErrorCode::invalid_input,"empty ticket weight gcd");
            for (auto& row:rows) {
                const auto d=detail::decode_parts(row.value,false,false,"invalid positive ticket weight");
                const auto zeros=static_cast<int>(std::countr_zero(d.significand));
                const auto shift=d.exponent+zeros-minimum;
                const Fixed128 aligned=Fixed128(d.significand>>zeros)<<static_cast<unsigned>(shift);
                const Fixed128 normalized=aligned/common;
                if (normalized==0 || normalized>std::numeric_limits<std::uint64_t>::max())
                    fail(ErrorCode::integer_bit_limit,"normalized ticket weight exceeds uint64");
                row.value=normalized.convert_to<std::uint64_t>();
            }
        }
        for (const auto& row:ticket_->rows[1]) bucket_add(ticket_->bucket,row.hand,Integer(row.value));
        Integer z=0;
        for (const auto& row:ticket_->rows[0]) {
            const Integer span=Integer(row.value)*ticket_compatible(row.hand);
            if (span<0 || width(span)>139)
                fail(ErrorCode::integer_bit_limit,"ticket compatible row mass width exceeded");
            z+=span;
            if (width(z)>150) fail(ErrorCode::integer_bit_limit,"ticket normalizer pre-check width exceeded");
        }
        if (z<=0) fail(ErrorCode::no_compatible_deals,"ticket ranges have no compatible deals");
        if (width(z)>64) fail(ErrorCode::integer_bit_limit,"joint ticket normalizer exceeds uint64");
        normalizer_=z;
        // Z checked before CDF allocation; no parallel spans/mass array.
        ticket_->cdf.reserve(sb.size());
        std::uint64_t running=0;
        for (const auto& row:ticket_->rows[0]) {
            const Integer span=Integer(row.value)*ticket_compatible(row.hand);
            if (width(span)>64) fail(ErrorCode::integer_bit_limit,"admitted CDF row exceeds uint64");
            running=add(running,span.convert_to<std::uint64_t>());
            ticket_->cdf.push_back(running);
        }
        if (running!=normalizer_.convert_to<std::uint64_t>() || h!=ticket_->rows[0].size()+ticket_->rows[1].size())
            fail(ErrorCode::invalid_query,"joint ticket CDF does not equal its normalizer");
    }
    PreparedPublicChance(const PreparedPublicChance&)=delete;
    PreparedPublicChance& operator=(const PreparedPublicChance&)=delete;
    PreparedPublicChance(PreparedPublicChance&&)=delete;
    PreparedPublicChance& operator=(PreparedPublicChance&&)=delete;
    // Decode one deterministic joint private-pair ticket and one independent
    // full-board rank. This is fixed to the original ordered PROOF9 range
    // owner; it adds no new owner, pair table, weighted contraction, or cache.
    // The callback must not retain the borrowed certificate or call another
    // mutating query on this owner. Its own work is accounted by its caller.
    template<class Callback>
    void with_joint_ticket(std::uint64_t private_ticket,std::uint64_t board_rank,Callback&& callback) {
        if (failed_) fail(ErrorCode::invalid_query,"prepared owner is poisoned");
        if (active_family_ || active_joint_ticket_) {
            failed_=true;
            fail(ErrorCode::invalid_query,"nested or conflicting prepared owner operation");
        }
        if (purpose_==Purpose::joint_tickets_v1) {
            with_weighted_joint_ticket(private_ticket,board_rank,std::forward<Callback>(callback));
            return;
        }
        try {
            if (!fixed_joint_ticket_domain())
                fail(ErrorCode::invalid_query,"joint tickets require the fixed ordered PROOF9 ranges and deck");
            if (private_ticket>=29 || board_rank>=20)
                fail(ErrorCode::invalid_query,"joint private ticket or board rank is out of range");
            if (joint_ticket_generation_==std::numeric_limits<std::uint64_t>::max() ||
                receipt_.joint_ticket_queries==std::numeric_limits<std::size_t>::max() ||
                receipt_.rank_calls>std::numeric_limits<std::size_t>::max()-2)
                fail(ErrorCode::invalid_query,"joint ticket generation or receipt exhausted");
            static_assert(joint_ticket_setup_reserve+joint_ticket_decode_reserve+
                joint_ticket_board_reserve+joint_ticket_rank_reserve+
                joint_ticket_margin_reserve==joint_ticket_max_work);
            admit(0,0,joint_ticket_max_entries,joint_ticket_max_payload_bits,5);
            charge(joint_ticket_max_work,receipt_.joint_ticket_work);
            receipt_.joint_ticket_setup_work=add(receipt_.joint_ticket_setup_work,joint_ticket_setup_reserve);
            receipt_.joint_ticket_decode_work=add(receipt_.joint_ticket_decode_work,joint_ticket_decode_reserve);
            receipt_.joint_ticket_board_work=add(receipt_.joint_ticket_board_work,joint_ticket_board_reserve);
            receipt_.joint_ticket_rank_work=add(receipt_.joint_ticket_rank_work,joint_ticket_rank_reserve);
            receipt_.joint_ticket_margin_work=add(receipt_.joint_ticket_margin_work,joint_ticket_margin_reserve);
            ++receipt_.joint_ticket_queries;

            Bucket opposite_all;
            for (std::size_t j=0;j<source_[1].size();++j)
                bucket_add(opposite_all,source_[1][j].hand,weights_[1][j]);
            const Integer zero_mass=0;
            std::array<std::uint64_t,2> owner_spans{};
            for (std::size_t i=0;i<2;++i) {
                const auto same=same_[0][i];
                const auto& exact_same=same==missing ? zero_mass : weights_[1][same];
                const Integer compatible_mass=compatible(opposite_all,source_[0][i].hand,exact_same);
                const auto expected_mass=i==0?11U:3U;
                if (compatible_mass!=expected_mass)
                    fail(ErrorCode::invalid_query,"joint ticket compatible mass changed");
                const Integer span=weights_[0][i]*compatible_mass;
                if (width(span)>6) fail(ErrorCode::invalid_query,"joint ticket owner span width changed");
                owner_spans[i]=span.convert_to<std::uint64_t>();
            }
            if (owner_spans[0]!=11 || owner_spans[1]!=18 || owner_spans[0]+owner_spans[1]!=29)
                fail(ErrorCode::invalid_query,"joint ticket exact 3/8/18 CDF changed");
            std::size_t own_index=missing,opposite_index=missing;
            std::uint64_t local_ticket=private_ticket;
            for (std::size_t i=0;i<2;++i) {
                if (local_ticket<owner_spans[i]) { own_index=i; break; }
                local_ticket-=owner_spans[i];
            }
            if (own_index==missing)
                fail(ErrorCode::invalid_query,"joint ticket escaped compatible first-seat CDF");
            const auto own_weight=weights_[0][own_index].convert_to<std::uint64_t>();
            if (!own_weight) fail(ErrorCode::invalid_query,"joint ticket has zero first-seat weight");
            auto opposite_ticket=local_ticket/own_weight;
            for (std::size_t j=0;j<2;++j) if (!(masks_[0][own_index]&masks_[1][j])) {
                const auto amount=weights_[1][j].convert_to<std::uint64_t>();
                if (opposite_ticket<amount) { opposite_index=j; break; }
                opposite_ticket-=amount;
            }
            if (opposite_index==missing)
                fail(ErrorCode::invalid_query,"joint ticket escaped compatible second-seat CDF");
            ++receipt_.joint_ticket_decodes;

            const std::array<std::size_t,2> indices{own_index,opposite_index};
            const std::array<Hand,2> holdings{source_[0][own_index].hand,source_[1][opposite_index].hand};
            const auto board=unrank_joint_board(holdings,board_rank);
            ++receipt_.joint_ticket_board_unranks;
            const std::array<std::uint8_t,7> first_cards{holdings[0].first,holdings[0].second,
                board[0],board[1],board[2],board[3],board[4]};
            const std::array<std::uint8_t,7> second_cards{holdings[1].first,holdings[1].second,
                board[0],board[1],board[2],board[3],board[4]};
            const auto first_rank=detail::rank_seven(first_cards);
            const auto second_rank=detail::rank_seven(second_cards);
            const int sign=second_rank<first_rank?1:(first_rank<second_rank?-1:0);
            receipt_.rank_calls+=2;
            ++joint_ticket_generation_;
            active_joint_ticket_=true;
            JointTicketCertificate certificate(this,joint_ticket_generation_,private_ticket,board_rank,
                indices,holdings,board,sign);
            std::invoke(std::forward<Callback>(callback),
                        static_cast<const JointTicketCertificate&>(certificate));
            if (failed_ || !active_joint_ticket_ || joint_ticket_generation_!=certificate.generation_)
                fail(ErrorCode::invalid_query,"joint ticket callback invalidated its borrowed certificate");
            active_joint_ticket_=false;
        } catch (...) { active_joint_ticket_=false; failed_=true; throw; }
    }
    [[nodiscard]] Contraction contraction(std::size_t player,std::span<const std::uint8_t> prefix,
            TerminalKind kind,std::span<const Integer> opposite_numerators,std::size_t reach_exponent) {
        require_legacy_mode();
        if (failed_) fail(ErrorCode::invalid_query,"prepared owner is poisoned");
        try {
            if (active_joint_ticket_) fail(ErrorCode::invalid_query,"contraction inside joint ticket callback");
            if (active_family_) fail(ErrorCode::invalid_query,"unscoped query inside prepared reach family");
            Contraction result;
            const auto scale=contract(player,prefix,kind,opposite_numerators,reach_exponent,{},&result.numerators);
            result.prefix_divisor=scale.prefix_divisor;
            result.reach_exponent=scale.reach_exponent;
            return result;
        } catch (...) { failed_=true; throw; }
    }
    // The output must be disjoint from the opposite reach. Consume it only
    // after a successful query; the owner is poisoned on any failure.
    [[nodiscard]] ContractionScale contraction_into(std::size_t player,std::span<const std::uint8_t> prefix,
            TerminalKind kind,std::span<const Integer> opposite_numerators,std::size_t reach_exponent,
            std::span<Integer> output) {
        require_legacy_mode();
        if (failed_) fail(ErrorCode::invalid_query,"prepared owner is poisoned");
        try {
            if (active_joint_ticket_) fail(ErrorCode::invalid_query,"contraction inside joint ticket callback");
            if (active_family_) fail(ErrorCode::invalid_query,"unscoped query inside prepared reach family");
            return contract(player,prefix,kind,opposite_numerators,reach_exponent,output,nullptr);
        } catch (...) { failed_=true; throw; }
    }

    // At most one pair of weighted reaches stays live. The callback streams
    // boards and may only use the scoped showdown entry point.
    template<class VisitBoards>
    void with_showdown_reaches(std::array<ReachInput,2> input,VisitBoards&& visit_boards) {
        require_legacy_mode();
        if (failed_) fail(ErrorCode::invalid_query,"prepared owner is poisoned");
        if (active_family_ || active_joint_ticket_) {
            failed_=true;
            fail(ErrorCode::invalid_query,"nested prepared query scope");
        }
        try {
            WeightedFamily family;
            prepare_family(input,family);
            active_family_=&family;
            ++receipt_.weighted_families;
            std::invoke(visit_boards);
            active_family_=nullptr;
            if (failed_) fail(ErrorCode::invalid_query,"prepared reach family failed");
        } catch (...) { active_family_=nullptr; failed_=true; throw; }
    }

    [[nodiscard]] Contraction family_showdown(std::size_t player,std::span<const std::uint8_t> board) {
        require_legacy_mode();
        if (failed_) fail(ErrorCode::invalid_query,"prepared owner is poisoned");
        try {
            if (active_joint_ticket_) fail(ErrorCode::invalid_query,"showdown inside joint ticket callback");
            if (!active_family_) fail(ErrorCode::invalid_query,"showdown requires a prepared reach family");
            Contraction result;
            const auto scale=contract<true>(player,board,TerminalKind::showdown,{},0,{},&result.numerators);
            result.prefix_divisor=scale.prefix_divisor;
            result.reach_exponent=scale.reach_exponent;
            ++receipt_.weighted_showdowns;
            return result;
        } catch (...) { failed_=true; throw; }
    }
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    [[nodiscard]] bool matches_full52_uniform_ticket_range(std::size_t seat) const noexcept {
        if (!ticket_ || failed_ || seat>=2 || ticket_->rows[seat].size()!=1326) return false;
        std::size_t i=0;
        for (std::uint8_t a=0;a<52;++a) for (std::uint8_t b=a+1;b<52;++b) {
            const auto& row=ticket_->rows[seat][i++];
            if (row.hand.first!=a || row.hand.second!=b || row.value!=1) return false;
        }
        return i==1326;
    }
#endif
    [[nodiscard]] bool is_full52_ticket_deck() const noexcept {
        return ticket_ && deck_.mode==chance::DeckMode::full52 && deck_.count==52;
    }
#endif
    [[nodiscard]] const Integer& normalizer_integer() const noexcept { return normalizer_; }
    [[nodiscard]] const Receipt& receipt() const noexcept { return receipt_; }
    [[nodiscard]] const chance::Receipt& prior_receipt() const {
        if (purpose_!=Purpose::legacy_contractions || !prior_)
            fail(ErrorCode::invalid_query,"ticket-only owner has no legacy prior receipt");
        return prior_->receipt();
    }
    [[nodiscard]] Purpose purpose() const noexcept { return purpose_; }
    [[nodiscard]] std::array<std::size_t,2> declared_hand_counts() const noexcept {
        return ticket_ ? std::array<std::size_t,2>{ticket_->rows[0].size(),ticket_->rows[1].size()} :
            std::array<std::size_t,2>{source_[0].size(),source_[1].size()};
    }
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
    [[nodiscard]] bool matches_normalized_ticket_range(std::size_t seat,
            std::span<const Hand> holdings, std::span<const std::uint64_t> weights) const noexcept {
        if (!ticket_ || failed_ || seat >= 2 || holdings.size() != weights.size()
                || holdings.size() != ticket_->rows[seat].size())
            return false;
        for (std::size_t i = 0; i < holdings.size(); ++i) {
            const auto& row = ticket_->rows[seat][i];
            if (row.hand.first != holdings[i].first || row.hand.second != holdings[i].second || row.value != weights[i])
                return false;
        }
        return true;
    }
#endif
    struct NormalizationReceipt { int power=0; Fixed128 gcd=0; };
    [[nodiscard]] NormalizationReceipt ticket_normalization(std::size_t seat) const {
        if (!ticket_ || seat>1 || failed_) fail(ErrorCode::invalid_query,"invalid ticket normalization receipt");
        return {ticket_->scale_power[seat],ticket_->scale_gcd[seat]};
    }
    [[nodiscard]] RankIndexReceipt rank_index_receipt() const noexcept {
        if (!index_) return {};
        return {cache_.size(),index_fixed_entries+index_entry_words*cache_.size(),index_->size,
            index_->searches,index_->updates,index_->lookup_work,index_->update_work,index_->setup_work};
    }
    [[nodiscard]] bool failed() const noexcept { return failed_; }
private:
    Limits limits_{}; DeckDefinition deck_{};
    const RankCacheKey rank_cache_key_;
    const ContractionKernel contraction_kernel_;
    const Purpose purpose_=Purpose::legacy_contractions;
    std::unique_ptr<TicketState> ticket_;
    Receipt receipt_{}; bool failed_=false,active_joint_ticket_=false;
    std::uint64_t joint_ticket_generation_=0;
    const WeightedFamily* active_family_=nullptr;
    std::uint64_t deck_mask_=0,clock_=0;
    std::array<std::vector<WeightedHand>,2> source_;
    std::unique_ptr<const chance::PublicChanceKernel> prior_;
    std::array<std::vector<Integer>,2> weights_;
    std::array<std::vector<std::size_t>,2> weight_bits_,same_;
    std::array<std::vector<std::uint64_t>,2> masks_;
    std::array<std::size_t,2> max_weight_bits_{};
    Integer normalizer_=0;
    std::vector<Plane> cache_;
    std::unique_ptr<RankIndex> index_;
    std::size_t recent_=missing;
    [[nodiscard]] std::size_t total_hands() const noexcept { return source_[0].size()+source_[1].size(); }
};
} // namespace openpoker::prepared_public_chance
