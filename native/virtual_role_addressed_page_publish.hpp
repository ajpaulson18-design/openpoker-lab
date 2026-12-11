#pragma once
// Prospective process-level exclusive writer and immutable-prefix publication.
// Only an isolated local fixture and externally trusted predecessor/candidate
// identities are admitted. Process-crash controls are not power-loss proof.
#include "virtual_role_addressed_page_log.hpp"
#include "dyadic_policy.hpp"
#ifndef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
#error "addressed publisher requires the exact durable training census contract"
#endif
#include <cstdlib>
#include <cstdio>
#include <cerrno>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace openpoker::virtual_role_addressed_page_publish {
namespace a=virtual_role_addressed_page_log;
namespace p=virtual_role_authenticated_pages;
namespace cow=virtual_role_authenticated_page_cow;
namespace cold=virtual_role_cold_rows;
namespace policy=dyadic_policy;
using p::Word;using p::Hash;using p::Bytes;using p::Entry;using p::require;
namespace fs=std::filesystem;
inline constexpr std::size_t new_pages_cap=128,new_rows_cap=64;
inline constexpr Word page_delta_cap=new_pages_cap*p::page_cap,row_delta_cap=new_rows_cap*289;
inline bool plain_path(const fs::path& name) {
    if(fs::is_symlink(name))return false;
#ifdef _WIN32
    const auto attrs=GetFileAttributesW(name.c_str());
    return attrs!=INVALID_FILE_ATTRIBUTES && !(attrs&FILE_ATTRIBUTE_REPARSE_POINT);
#else
    return true;
#endif
}
inline fs::path directory(const fs::path& path) {
    require(fs::is_directory(path) && plain_path(path),"addressed publisher regular local fixture directory");
    return fs::absolute(path).lexically_normal();
}

class File final {
#ifdef _WIN32
    HANDLE fd_=INVALID_HANDLE_VALUE;
    void seek(Word offset) {
        LARGE_INTEGER at{};at.QuadPart=static_cast<LONGLONG>(offset);
        require(SetFilePointerEx(fd_,at,nullptr,FILE_BEGIN)!=0,"addressed publisher exact seek");
    }
#else
    int fd_=-1;
#endif
public:
    enum class Mode {read,existing_write,new_file};
    File(const fs::path& path,Mode mode) {
        if(mode!=Mode::new_file)require(fs::is_regular_file(path) && plain_path(path),
            "addressed publisher regular nonsymlink artifact");
        else require(!fs::exists(path) && !fs::is_symlink(path),"addressed publisher fresh named artifact");
#ifdef _WIN32
        const DWORD access=mode==Mode::read?GENERIC_READ:GENERIC_READ|GENERIC_WRITE;
        const DWORD create=mode==Mode::new_file?CREATE_NEW:OPEN_EXISTING;
        fd_=CreateFileW(path.c_str(),access,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,create,
            FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        require(fd_!=INVALID_HANDLE_VALUE,"addressed publisher exact artifact open");
        BY_HANDLE_FILE_INFORMATION info{};
        if(!GetFileInformationByHandle(fd_,&info) || (info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))) {
            CloseHandle(fd_);fd_=INVALID_HANDLE_VALUE;throw std::runtime_error("addressed publisher regular file handle");
        }
#else
        const int flags=mode==Mode::read?O_RDONLY:mode==Mode::new_file?O_RDWR|O_CREAT|O_EXCL:O_RDWR;
        fd_=::open(path.c_str(),flags|O_CLOEXEC|O_NOFOLLOW,0600);
        require(fd_>=0,"addressed publisher exact artifact open");
        struct stat info{};
        if(::fstat(fd_,&info)!=0 || !S_ISREG(info.st_mode)) {
            ::close(fd_);fd_=-1;throw std::runtime_error("addressed publisher regular file handle");
        }
#endif
    }
    File(const File&)=delete;File& operator=(const File&)=delete;
    ~File(){
#ifdef _WIN32
        if(fd_!=INVALID_HANDLE_VALUE)CloseHandle(fd_);
#else
        if(fd_>=0)::close(fd_);
#endif
    }
    [[nodiscard]] Word size() const {
#ifdef _WIN32
        LARGE_INTEGER result{};require(GetFileSizeEx(fd_,&result)!=0 && result.QuadPart>=0,
            "addressed publisher exact artifact extent");return static_cast<Word>(result.QuadPart);
#else
        struct stat result{};require(::fstat(fd_,&result)==0 && result.st_size>=0,
            "addressed publisher exact artifact extent");return static_cast<Word>(result.st_size);
#endif
    }
    void read(Word offset,std::span<unsigned char> raw) {
        const auto extent=size();
        require(offset<=extent && raw.size()<=extent-offset,"addressed publisher bounded exact file read");
#ifdef _WIN32
        seek(offset);std::size_t at=0;
        while(at<raw.size()) {
            DWORD got=0;const auto chunk=static_cast<DWORD>(raw.size()-at);
            require(ReadFile(fd_,raw.data()+at,chunk,&got,nullptr)!=0 && got>0,
                "addressed publisher complete physical read");at+=got;
        }
#else
        std::size_t at=0;
        while(at<raw.size()) {
            const auto got=::pread(fd_,raw.data()+at,raw.size()-at,static_cast<off_t>(offset+at));
            if(got<0 && errno==EINTR)continue;
            require(got>0,"addressed publisher complete physical read");at+=static_cast<std::size_t>(got);
        }
#endif
    }
    void append(Bytes raw,Word expected,Word limit) {
        require(size()==expected && expected<=limit && raw.size()<=limit-expected,
            "addressed publisher bounded contiguous physical append");
#ifdef _WIN32
        seek(expected);std::size_t at=0;
        while(at<raw.size()) {
            DWORD wrote=0;const auto chunk=static_cast<DWORD>(raw.size()-at);
            require(WriteFile(fd_,raw.data()+at,chunk,&wrote,nullptr)!=0 && wrote>0,
                "addressed publisher complete physical append");at+=wrote;
        }
#else
        std::size_t at=0;
        while(at<raw.size()) {
            const auto wrote=::pwrite(fd_,raw.data()+at,raw.size()-at,static_cast<off_t>(expected+at));
            if(wrote<0 && errno==EINTR)continue;
            require(wrote>0,"addressed publisher complete physical append");at+=static_cast<std::size_t>(wrote);
        }
#endif
        require(size()==expected+raw.size(),"addressed publisher exact appended extent");
    }
    void truncate(Word target) {
        require(target<=size(),"addressed publisher may truncate only uncommitted suffix");
#ifdef _WIN32
        seek(target);require(SetEndOfFile(fd_)!=0,"addressed publisher exact suffix truncation");
#else
        require(::ftruncate(fd_,static_cast<off_t>(target))==0,"addressed publisher exact suffix truncation");
#endif
        require(size()==target,"addressed publisher exact recovered extent");
    }
    void flush() {
#ifdef _WIN32
        require(FlushFileBuffers(fd_)!=0,"addressed publisher native file flush");
#else
        require(::fsync(fd_)==0,"addressed publisher native file flush");
#endif
    }
};

class Lock final {
#ifdef _WIN32
    HANDLE fd_=INVALID_HANDLE_VALUE;
#else
    int fd_=-1;
#endif
public:
    explicit Lock(const fs::path& path) {
        require((!fs::exists(path) && !fs::is_symlink(path)) ||
            (fs::is_regular_file(path) && plain_path(path)),"addressed publisher regular writer lock path");
#ifdef _WIN32
        fd_=CreateFileW(path.c_str(),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,
            FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        if(fd_==INVALID_HANDLE_VALUE) {
            const auto error=GetLastError();
            require(error!=ERROR_SHARING_VIOLATION && error!=ERROR_LOCK_VIOLATION,
                "addressed publisher writer lock busy");
            throw std::runtime_error("addressed publisher exclusive writer lock open");
        }
        BY_HANDLE_FILE_INFORMATION info{};
        if(!GetFileInformationByHandle(fd_,&info) || (info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))) {
            CloseHandle(fd_);fd_=INVALID_HANDLE_VALUE;throw std::runtime_error("addressed publisher regular writer lock handle");
        }
#else
        fd_=::open(path.c_str(),O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);
        require(fd_>=0,"addressed publisher exclusive writer lock open");
        struct stat info{};
        if(::fstat(fd_,&info)!=0 || !S_ISREG(info.st_mode)) {
            ::close(fd_);fd_=-1;throw std::runtime_error("addressed publisher regular writer lock handle");
        }
        if(::flock(fd_,LOCK_EX|LOCK_NB)!=0) {
            const int error=errno;::close(fd_);fd_=-1;
            require(error!=EWOULDBLOCK && error!=EAGAIN,"addressed publisher writer lock busy");
            throw std::runtime_error("addressed publisher exclusive writer lock acquisition");
        }
#endif
    }
    Lock(const Lock&)=delete;Lock& operator=(const Lock&)=delete;
    ~Lock(){
#ifdef _WIN32
        if(fd_!=INVALID_HANDLE_VALUE)CloseHandle(fd_);
#else
        if(fd_>=0)::close(fd_);
#endif
    }
};
inline void replace_current(const fs::path& temp,const fs::path& current) {
    require(temp.parent_path()==current.parent_path(),"addressed publisher same-directory pointer paths");
    require(fs::is_regular_file(temp) && plain_path(temp) && fs::is_regular_file(current) && plain_path(current),
        "addressed publisher named pointer files");
#ifdef _WIN32
    require(MoveFileExW(temp.c_str(),current.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0,
        "addressed publisher atomic same-directory pointer replace");
#else
    require(::rename(temp.c_str(),current.c_str())==0,"addressed publisher atomic same-directory pointer replace");
#endif
}
inline void flush_pointer_directory(const fs::path& state) {
#ifndef _WIN32
    const int fd=::open(state.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    require(fd>=0,"addressed publisher directory flush open");const auto result=::fsync(fd);::close(fd);
    require(result==0,"addressed publisher directory flush");
#else
    // MOVEFILE_WRITE_THROUGH is used above; process-crash evidence is
    // intentionally not represented as a power-loss or directory-fsync proof.
    (void)state;
#endif
}
inline void crash(unsigned requested,unsigned point) {
    if(requested==point)std::_Exit(static_cast<int>(90+point)); // no destructor cleanup
}

struct Receipt {
    Word old_epoch=0,new_epoch=0,truncated_rows=0,truncated_pages=0,removed_temp=0;
    Word appended_rows=0,appended_pages=0,new_pages=0,new_records=0,old_child_reads=0;
    Word row_flushes=0,page_flushes=0,frame_flushes=0,pointer_replacements=0;
    Word exact_quantized_rows=0,quantizer_work=0;
    [[nodiscard]] std::array<Word,16> values() const {
        return {old_epoch,new_epoch,truncated_rows,truncated_pages,removed_temp,appended_rows,appended_pages,
            new_pages,new_records,old_child_reads,row_flushes,page_flushes,frame_flushes,pointer_replacements,
            exact_quantized_rows,quantizer_work};
    }
};
struct GenerationPointer {
    using Trust=Hash;
    static constexpr auto current="current.bin", pending="current.next";
    static constexpr auto other_current="current.root.bin", other_pending="current.root.next";
    static constexpr auto size=a::frame_bytes;

    static const Hash& generation(const Trust& trust) {return trust;}
    static a::Generation admit(Bytes raw,const a::Identity& identity,const Trust& trust,Word epoch,Word rows,Word pages) {
        return a::parse_frame(raw,trust,identity,epoch,rows,pages);
    }
    static void require_successor(const Trust&,const Trust&,Bytes) {}
};

template<class Pointer>
class BasicPublisher final {
    using Trust=typename Pointer::Trust;
    fs::path state_;
    Lock lock_;
    File pages_,rows_;
    a::Generation current_{};
    Trust trust_{};
    Receipt receipt_{};

    a::Page old_page(const a::Ref& ref,Word row_extent) {
        ref.within(current_.pages);
        a::Page page{};page.size=static_cast<std::size_t>(ref.size());
        pages_.read(ref.offset(),std::span(page.raw).first(page.size));
        a::validate_page(page,ref,row_extent);return page;
    }
    std::array<unsigned char,Pointer::size> current_wire() {
        File input(state_/Pointer::current,File::Mode::read);
        require(input.size()==Pointer::size,"addressed publisher exact current frame extent");
        std::array<unsigned char,Pointer::size> raw{};input.read(0,raw);return raw;
    }
    static policy::Limits publication_quantizer_limits() {
        policy::Limits limits;
        limits.work=new_rows_cap*12'000;limits.integer_bits=704;limits.entries=256;
        limits.integer_payload_bits=128*1024;limits.profile=policy::Profile::legacy;
        limits.division_kernel=policy::DivisionKernel::separate;limits.mixed_cache=false;
        return limits;
    }
    static void validate_training_record(const Entry& entry,Bytes bytes,Word epoch,policy::Quantizer& quantizer) {
        cold::Record raw{};std::copy(bytes.begin(),bytes.end(),raw.begin());
        cold::compact::unpack(raw,bytes.size());
        cold::validate_record(raw,entry.shape,epoch,1326);
        cold::ReopenCensus census{};
        cold::accumulate_reopen_census(census,raw,entry.shape);
        require(census.rows==1 && census.slots==entry.shape.actions && census.payload_bits==entry.payload &&
            census.regret_cells==entry.regret_cells && census.average_cells==entry.average_cells &&
            census.policy_cells==entry.policy_cells,"addressed publisher exact complete durable training census");
        std::array<policy::Integer,4> regrets{};
        for(std::size_t i=0;i<entry.shape.actions;++i) {
            const auto at=cold::descriptor_bytes+i*cold::action_bytes;
            policy::Integer integer=0;
            for(std::size_t j=6;j>0;--j){integer<<=64;integer+=cold::word(raw,at+8*(j-1));}
            if(cold::word(raw,at+40)>>63)integer-=(policy::Integer(1)<<384);
            regrets[i]=std::move(integer);
        }
        const auto calculated=quantizer.regret_policy(std::span(regrets).first(static_cast<std::size_t>(entry.shape.actions)));
        for(std::size_t i=0;i<entry.shape.actions;++i)require(calculated.units()[i]==
            cold::word(raw,cold::descriptor_bytes+i*cold::action_bytes+56),
            "addressed publisher exact Q52 regret quantization");
    }
    // The old root is externally trusted. Every new page/record is checked
    // independently here, including new-page reachability and exact new
    // row append coverage. Old untouched descendants need not be scanned.
    void validate_delta(const a::Generation& next,Bytes pages,Bytes rows) {
        require(pages.size()<=page_delta_cap && rows.size()<=row_delta_cap,
            "addressed publisher bounded candidate delta inventory");
        struct NewPage {a::Ref ref{};Word parents=0;};
        std::array<NewPage,new_pages_cap> seen{};
        std::array<Entry,new_rows_cap> records{};
        std::size_t used=0,record_count=0,at=0;
        while(at<pages.size()) {
            require(used<seen.size() && p::header<=pages.size()-at,"addressed publisher complete new page header");
            const auto remain=pages.subspan(at);
            const auto kind=p::word(remain,8),n=p::word(remain,16);
            require(p::magic(remain,"OPLMPI02") && kind<=1 && n>0 && n<=(kind?p::branch_max:p::leaf_max),
                "addressed publisher exact new page kind and count");
            const auto length=p::header+static_cast<std::size_t>(n)*(kind?a::ref_bytes:p::leaf_bytes);
            require(length<=remain.size(),"addressed publisher complete exact new page bytes");
            a::Page page{};page.size=length;std::copy_n(remain.begin(),length,page.raw.begin());
            a::Ref ref{};ref.where=a::address(current_.pages+at,length);
            ref.base.digest=p::hash(page.bytes(),a::page_domain);
            ref.base.lo=p::word(remain,24);ref.base.hi=p::word(remain,32);
            for(std::size_t i=0;i<ref.base.aggregate.size();++i)ref.base.aggregate[i]=p::word(remain,40+8*i);
            a::validate_page(page,ref,next.rows);
            if(page.leaf) {
                for(std::size_t i=0;i<page.count;++i) {
                    const auto e=p::read_entry(page.bytes(),p::header+i*p::leaf_bytes);
                    if(!e.present)continue;
                    if(e.offset<current_.rows)require(e.size<=current_.rows-e.offset,"addressed publisher row crosses prior extent");
                    else {
                        require(record_count<records.size(),"addressed publisher bounded new live row inventory");
                        records[record_count++]=e;
                    }
                }
            } else {
                for(std::size_t i=0;i<page.count;++i) {
                    const auto child=a::read_ref(page.bytes(),p::header+i*a::ref_bytes);
                    if(child.offset()<current_.pages) {
                        (void)old_page(child,current_.rows);++receipt_.old_child_reads;
                    } else {
                        auto parented=std::find_if(seen.begin(),seen.begin()+static_cast<std::ptrdiff_t>(used),
                            [&](const NewPage& v){return v.ref==child;});
                        require(parented!=seen.begin()+static_cast<std::ptrdiff_t>(used) && !parented->parents,
                            "addressed publisher new child must refer to one exact earlier new page");
                        ++parented->parents;
                    }
                }
            }
            seen[used++].ref=ref;at+=length;
        }
        require(at==pages.size(),"addressed publisher exact new page delta extent");
        if(used) {
            require(seen[used-1].ref==next.root && !seen[used-1].parents,
                "addressed publisher exact last new page successor root");
            for(std::size_t i=0;i+1<used;++i)require(seen[i].parents==1,
                "addressed publisher all new nonroot pages singly reachable");
        } else {
            require(next.root==current_.root,"addressed publisher zero-page delta must preserve root");
        }
        std::sort(records.begin(),records.begin()+static_cast<std::ptrdiff_t>(record_count),
            [](const Entry& x,const Entry& y){return x.offset<y.offset;});
        at=0;policy::Quantizer quantizer(publication_quantizer_limits());
        for(std::size_t i=0;i<record_count;++i) {
            const auto& e=records[i];
            require(e.size<=rows.size()-at,"addressed publisher bounded complete exact new row");
            const auto frame=rows.subspan(at,static_cast<std::size_t>(e.size));
            cow::validate_appended_record(e,frame,next.epoch,current_.rows+at);
            validate_training_record(e,frame,next.epoch,quantizer);
            at+=static_cast<std::size_t>(e.size);
        }
        require(at==rows.size(),"addressed publisher all appended new rows exactly referenced");
        require(quantizer.receipt().rows==record_count && quantizer.receipt().work<=new_rows_cap*12'000,
            "addressed publisher exact bounded new-row quantization work");
        receipt_.new_pages=used;receipt_.new_records=record_count;
        receipt_.exact_quantized_rows=quantizer.receipt().rows;receipt_.quantizer_work=quantizer.receipt().work;
    }
public:
    BasicPublisher(const fs::path& state,const a::Identity& identity,const Trust& trust,Word epoch)
        :state_(directory(state)),lock_(state_/"writer.lock"),pages_(state_/"pages.bin",File::Mode::existing_write),
         rows_(state_/"rows.bin",File::Mode::existing_write),trust_(trust) {
        for(const auto name:{Pointer::other_current,Pointer::other_pending}) {
            const auto other=state_/name;
            require(!fs::exists(other) && !fs::is_symlink(other),"addressed publisher exclusive current pointer format");
        }
        require(pages_.size()<=a::page_log_cap && rows_.size()<=a::row_log_cap,"addressed publisher bounded physical extents");
        const auto raw=current_wire();
        current_=Pointer::admit(raw,identity,trust,epoch,rows_.size(),pages_.size());
        (void)old_page(current_.root,current_.rows);
        receipt_.old_epoch=current_.epoch;receipt_.new_epoch=current_.epoch;
    }
    [[nodiscard]] const a::Generation& current() const noexcept{return current_;}
    [[nodiscard]] const Receipt& receipt() const noexcept{return receipt_;}
    void recover() {
        require(rows_.size()>=current_.rows && pages_.size()>=current_.pages,
            "addressed publisher cannot recover missing committed bytes");
        // A late failure after replacement must never let this old owner truncate the new state.
        const auto raw=current_wire();
        require(Pointer::admit(raw,current_.identity,trust_,current_.epoch,rows_.size(),pages_.size())==current_,
            "addressed publisher unchanged authoritative pointer during recovery");
        const auto temp=state_/Pointer::pending;
        // Validate the named stale artifact before mutating any tail.
        if(fs::exists(temp)||fs::is_symlink(temp))
            require(fs::is_regular_file(temp) && plain_path(temp) && fs::file_size(temp)<=Pointer::size,
                "addressed publisher bounded regular stale pointer candidate");
        receipt_.truncated_rows=rows_.size()-current_.rows;receipt_.truncated_pages=pages_.size()-current_.pages;
        if(receipt_.truncated_rows){rows_.truncate(current_.rows);rows_.flush();++receipt_.row_flushes;}
        if(receipt_.truncated_pages){pages_.truncate(current_.pages);pages_.flush();++receipt_.page_flushes;}
        if(fs::exists(temp)) {
            require(fs::remove(temp),"addressed publisher remove only authenticated named stale candidate");
            receipt_.removed_temp=1;
        }
    }
    void publish(Bytes candidate,const Trust& next_trust,Bytes page_delta,Bytes row_delta,unsigned failpoint) {
        require(failpoint<=8 && current_.epoch<48 && page_delta.size()<=a::page_log_cap-current_.pages &&
            row_delta.size()<=a::row_log_cap-current_.rows,"addressed publisher named bounded publication request");
        const Word next_pages=current_.pages+page_delta.size(),next_rows=current_.rows+row_delta.size();
        const auto next=Pointer::admit(candidate,current_.identity,next_trust,current_.epoch+1,next_rows,next_pages);
        Pointer::require_successor(trust_,next_trust,candidate);
        require(next.prior_mark==Pointer::generation(trust_) && next.prior_pages==current_.pages && next.prior_rows==current_.rows &&
            next.pages==next_pages && next.rows==next_rows && next.page_mark==p::hash(page_delta,a::page_delta_domain) &&
            next.row_mark==p::hash(row_delta,a::row_delta_domain),"addressed publisher exact predecessor and candidate delta digests");
        validate_delta(next,page_delta,row_delta);
        recover();crash(failpoint,1);
        const auto row_half=row_delta.size()/2;
        rows_.append(row_delta.first(row_half),current_.rows,a::row_log_cap);crash(failpoint,2);
        rows_.append(row_delta.subspan(row_half),current_.rows+row_half,a::row_log_cap);
        rows_.flush();++receipt_.row_flushes;crash(failpoint,3);
        const auto page_half=page_delta.size()/2;
        pages_.append(page_delta.first(page_half),current_.pages,a::page_log_cap);crash(failpoint,4);
        pages_.append(page_delta.subspan(page_half),current_.pages+page_half,a::page_log_cap);
        pages_.flush();++receipt_.page_flushes;crash(failpoint,5);
        const auto pending=state_/Pointer::pending;
        {
            File temp(pending,File::Mode::new_file);
            temp.append(candidate,0,Pointer::size);
            temp.flush();++receipt_.frame_flushes;
        }
        crash(failpoint,6);
        replace_current(pending,state_/Pointer::current);++receipt_.pointer_replacements;crash(failpoint,7);
        flush_pointer_directory(state_);crash(failpoint,8);
        require(pages_.size()==next.pages && rows_.size()==next.rows && !fs::exists(pending),
            "addressed publisher exact published physical extents");
        const auto committed=current_wire();
        require(std::equal(committed.begin(),committed.end(),candidate.begin()),"addressed publisher exact promoted current bytes");
        receipt_.new_epoch=next.epoch;receipt_.appended_rows=row_delta.size();receipt_.appended_pages=page_delta.size();
        current_=next;trust_=next_trust;
    }
};
using Publisher=BasicPublisher<GenerationPointer>;
}
