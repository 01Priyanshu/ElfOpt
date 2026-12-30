// Search equivalent arithmetic expressions on a shared value graph.
// Input and output contain operand values. Python handles machine registers.
#include <algorithm>
#include <cmath>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <sstream>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
#include <omp.h>

using namespace std;
using Num = int64_t;
using Wide = __int128_t;
struct Op { char op; Num a, b, v; };
using Graph = vector<Op>;
struct Puzzle {
    string id;
    Num cap;
    vector<Num> seeds, targets;
    Graph start;
};

static Num value(char op, Num x, Num y) {
    if (op == '+') return x+y;
    if (op == '-') return x-y;
    if (op == '*') return x*y;
    return x/y;
}

// A unique definition per value makes it possible to move an instruction
// without changing its meaning. Compact IDs make repeated trials inexpensive.
struct Node { int a, b; char op; };
struct Plan {
    int n, m;
    vector<Num> vals;
    vector<Node> recipe;
    vector<int> goals, order;
    unordered_map<Num,int> ids;
    vector<int> use;
    explicit Plan(const Puzzle& p, const Graph& g) {
        vals = p.seeds;
        n = vals.size();
        recipe.resize(n);
        for (int i=0; i<n; ++i) ids[vals[i]]=i;
        for (const auto &o:g) {
            if (ids.count(o.v)) continue;
            int a=ids.at(o.a), b=ids.at(o.b);
            int i=vals.size();
            ids[o.v]=i;
            vals.push_back(o.v);
            recipe.push_back({a,b,o.op});
            order.push_back(i);
        }
        m=vals.size();
        for (Num x:p.targets) goals.push_back(ids.at(x));
        recount();
    }
    void recount() {
        use.assign(vals.size(),0);
        for (int i:goals) ++use[i];
        for (int i:order) {
            auto [a,b,op]=recipe[i];
            ++use[a];
            if (b!=a) ++use[b];
        }
    }
    Graph exportGraph() const {
        Graph g;
        for (int i:order) {
            auto [a,b,op]=recipe[i];
            g.push_back({op,vals[a],vals[b],vals[i]});
        }
        return g;
    }
};

// Recompute pressure on cuts between instructions, including the temporary
// destination needed for a terminal result. An instruction can reuse a source
// at the end of its lifetime.
static int pressure(const Plan &p, const vector<int>& order, vector<int>& load) {
    vector<char> live(p.vals.size());
    int count=0, high=0;
    load.resize(order.size());
    for (int j=int(order.size())-1; j>=0; --j) {
        int i=order[j];
        load[j]=count+!live[i];
        high=max(high,load[j]);
        count-=live[i];
        live[i]=0;
        auto [a,b,op]=p.recipe[i];
        count+=!live[a]; live[a]=1;
        count+=!live[b]; live[b]=1;
    }
    return high;
}

// Pull a consumer toward its inputs, or delay a producer until its first
// consumer. Only moves across independent nodes are eligible.
static bool pack(const Plan& p, vector<int>& order, int effort) {
    vector<int> load;
    for (int step=0;step<=effort;++step) {
        int high=pressure(p,order,load);
        if (high<=48) return true;
        if (step==effort || high>55) break;
        int m=order.size();
        vector<int> pos(p.vals.size(),-1), last(pos), prev(pos);
        for (int j=0;j<m;++j) {
            pos[order[j]]=j;
            auto [a,b,op]=p.recipe[order[j]];
            for (int x:{a,b}) if(last[x]!=j) { prev[x]=last[x];last[x]=j; }
        }
        auto penalty=[](int k){return k<=47?k:100*(k-47)*(k-47);};
        int best=0,src=-1,dst=-1;
        for(int i=0;i<m;++i){
            int v=order[i],out=last[v]>=0;
            auto [x,y,op]=p.recipe[v];
            int score=0;
            for(int j=i-1;j>=0;--j){
                if(order[j]==x||order[j]==y)break;
                int delta=out-(last[x]==i&&prev[x]<=j)-(x!=y&&last[y]==i&&prev[y]<=j);
                if(delta>0)break;
                score+=penalty(load[j]+delta)-penalty(load[j]);
                if(score<best){best=score;src=i;dst=j;}
            }
            score=0;
            for(int j=i+1;j<m;++j){
                auto [a,b,kind]=p.recipe[order[j]];
                if(a==v||b==v)break;
                int delta=-out+(last[x]<=j)+(x!=y&&last[y]<=j);
                if(delta>0)break;
                score+=penalty(load[j]+delta)-penalty(load[j]);
                if(score<best){best=score;src=i;dst=j;}
            }
        }
        if(src<0)break;
        int v=order[src];
        order.erase(order.begin()+src);
        order.insert(order.begin()+dst,v);
    }
    return false;
}

// Map one-step expressions to operand IDs. Alternative decompositions of a
// value are kept, since one may depend on the node we want to replace.
struct Link { Node r; int next; };
struct Index {
    vector<int> head;
    vector<Num> key;
    vector<Link> pool;
    vector<int> filled;
    uint64_t mask;
    explicit Index(int count) {
        int cap=1024;
        while(cap<6*count*count)cap*=2;
        key.resize(cap,0); head.resize(cap,-1);mask=cap-1;
        pool.reserve(2*count*count);
    }
    inline int slot(Num x) const {
        uint64_t h=uint64_t(x)*0x9e3779b97f4a7c15ULL;
        int k=(h^(h>>32))&mask;
        while(key[k]&&key[k]!=x) k=(k+1)&mask;
        return k;
    }
    inline int find(Num x) const {return x>0?head[slot(x)]:-1;}
    void insert(Num x,int a,int b,char op) {
        int k=slot(x);
        if(!key[k]) {key[k]=x;filled.push_back(k);}
        pool.push_back({{a,b,op},head[k]});
        head[k]=int(pool.size())-1;
    }
    void build(const Plan& p, Num cap) {
        for(int k:filled){key[k]=0;head[k]=-1;}
        pool.clear();filled.clear();
        for(int i=0;i<p.m;++i)for(int j=0;j<=i;++j){
            Num a=p.vals[i],b=p.vals[j];
            if(a+b<=cap)insert(a+b,i,j,'+');
            if(a>b)insert(a-b,i,j,'-');
            if(b>a)insert(b-a,j,i,'-');
            if(Wide(a)*b<=cap)insert(a*b,i,j,'*');
            if(a%b==0)insert(a/b,i,j,'/');
            else if(b%a==0)insert(b/a,j,i,'/');
        }
    }
};


// Occasionally a value is computed twice only to save a register. Collapse
// duplicates and search legal topological orders with lower peak pressure.
static bool repack(Plan& p, mt19937& rng,int steps) {
    vector<int> load, pos(p.m,-1);
    auto cost=[&](const vector<int>& ord) {
        int high=pressure(p,ord,load);
        if(high<=48) return 0;
        int z=0;
        for(int x:load) {
            int d=max(x-48,0);
            z+=d*d*2000+max(0,x-44)*4+x/8;
        }
        return z;
    };
    auto &order=p.order;
    int m=order.size(),score=cost(order),best=score;
    auto saved=order;
    for(int iter=0; iter<steps && best; ++iter){
        if(iter%10000==0){order=saved;score=best;}
        for(int j=0;j<m;++j)pos[order[j]]=j;
        int a=rng()%m,v=order[a];
        auto r=p.recipe[v];
        int lo=max(pos[r.a],pos[r.b])+1,hi=m-1;
        for(int i=a+1;i<m;++i) {
            auto u=p.recipe[order[i]];
            if(u.a==v || u.b==v) {hi=i-1;break;}
        }
        int b=lo+int(rng()%(hi-lo+1));
        if(a==b)continue;
        auto proposed=order;
        proposed.erase(proposed.begin()+a);
        proposed.insert(proposed.begin()+b,v);
        int now=cost(proposed);
        double temp=1.0+double(10000-iter%10000)*0.04;
        if(now<=score || generate_canonical<double,32>(rng)<exp((score-now)/temp)){
            order.swap(proposed);score=now;
            if(now<best){best=now;saved=order;}
        }
    }
    order=saved;
    return best==0;
}

struct Change {
    int root;
    Node rule;
    array<Node,3> extra;
    int k;
};

// Enumerate a+b, a-b, b-a, a*b, a/b and b/a in reverse for one
// fixed argument. Tests use exact integer division, never floating point.
template<typename F> inline void inverse(Num t, Num x, Num cap, F visit) {
    if(t>x) visit(t-x,'+',false);
    if(x>t) visit(x-t,'-',false);
    if(t+x<=cap) visit(t+x,'-',true);
    if(t%x==0) visit(t/x,'*',false);
    if(x%t==0) visit(x/t,'/',false);
    if(Wide(x)*t<=cap) visit(x*t,'/',true);
}

static Node join(int a, int b, char op, bool rev) {
    return rev ? Node{b,a,op} : Node{a,b,op};
}

// A trial can reference a value originally produced later. Traverse the
// proposed dependencies in stable order, rejecting cycles before scheduling.
bool applyChange(Plan& p, const Change& c, int maxSize, int packSteps) {
    int m=p.m;
    auto old=p.recipe[c.root];
    p.recipe[c.root]=c.rule;
    for(int j=0;j<c.k;++j){
        auto u=c.extra[j];
        p.recipe.push_back(u);
        p.vals.push_back(value(u.op,p.vals[u.a],p.vals[u.b]));
    }
    vector<unsigned char> needed(m+c.k);
    vector<int> stack;
    for(int v:p.goals) stack.push_back(v);
    int cost=0;
    while(!stack.empty()){
        int v=stack.back();stack.pop_back();
        if(v<p.n || needed[v]) continue;
        needed[v]=1;
        if(++cost>maxSize) break;
        auto u=p.recipe[v];
        stack.push_back(u.a);stack.push_back(u.b);
    }
    vector<int> out;
    auto visit=[&](auto &self,int v)->bool{
        if(v<p.n||!needed[v]||needed[v]==3) return true;
        if(needed[v]==2) return false;
        needed[v]=2;
        auto u=p.recipe[v];
        if(!self(self,u.a)||!self(self,u.b))return false;
        needed[v]=3;out.push_back(v);
        return true;
    };
    bool ok=cost<=maxSize;
    if(ok)for(int v:p.order)if(!visit(visit,v)){ok=false;break;}
    if(ok&&int(out.size())==cost&&pack(p,out,packSteps)){
        p.order.swap(out);
        return true;
    }
    p.recipe[c.root]=old;
    p.vals.resize(m);p.recipe.resize(m);
    return false;
}

struct Search {
    const Puzzle &p;
    mt19937 rng;
    Index index;
    Search(const Puzzle& problem,unsigned seed):p(problem),rng(seed),
        index(problem.start.size()+problem.seeds.size()+12) {}

    // Count the full old subtree removable if we replace this definition.
    // Mark downstream values and the root, since using them would form a cycle.
    vector<char> blocked;
    vector<int> refs;
    int cut(const Plan &g,int root) {
        blocked.assign(g.m,0);blocked[root]=1;
        for(int v:g.order){
            auto u=g.recipe[v];
            if(blocked[u.a]||blocked[u.b])blocked[v]=1;
        }
        refs=g.use;
        auto drop=[&](auto& self, int v)->int{
            if(v<g.n)return 0;
            auto u=g.recipe[v];
            int k=1;
            if(!--refs[u.a]) k+=self(self,u.a);
            if(u.b!=u.a&&!--refs[u.b])k+=self(self,u.b);
            return k;
        };
        return drop(drop,root);
    }

    int pick(Num x) {
        int first=index.find(x);
        for(int i=first;i>=0;i=index.pool[i].next){
            auto r=index.pool[i].r;
            if(!blocked[r.a]&&!blocked[r.b])return i;
        }
        return -1;
    }

    bool revise(Plan &g,int v,int budget,int depth,bool allowTie) {
        Num t=g.vals[v];
        int m=g.m, limit=int(g.order.size())-!allowTie;
        auto old=g.recipe[v];
        vector<Change> candidates;
        for(int i=index.find(t);i>=0;i=index.pool[i].next){
            auto u=index.pool[i].r;
            if(blocked[u.a]||blocked[u.b]||(old.a==u.a&&old.b==u.b))continue;
            candidates.push_back({v,u,{},0});
        }
        auto test=[&](){
            shuffle(candidates.begin(),candidates.end(),rng);
            int tries=0;
            for(auto &c:candidates) {
                if(applyChange(g,c,limit,allowTie?2:16))return true;
                if(++tries>=24)break;
            }
            candidates.clear();return false;
        };
        if(!candidates.empty()&&test())return true;
        if(budget<2)return false;
        auto has=[&](Num x){return g.ids.find(x)!=g.ids.end();};
        for(int a=0;a<m;++a)if(!blocked[a]){
            inverse(t,g.vals[a],p.cap,[&](Num y,char op,bool rev){
                int j=pick(y);
                if(j<0||has(y))return;
                auto u=index.pool[j].r;
                candidates.push_back({v,join(a,m,op,rev),{u},1});
            });
        }
        if(!candidates.empty()&&test())return true;
        // A square may reuse its argument without computing it twice.
        Num root=Num(sqrtl((long double)t));
        if(root*root==t&&!has(root)){
            int q=pick(root);
            if(q>=0&&applyChange(g,{v,{m,m,'*'},{index.pool[q].r},1},limit,16))return true;
        }
        if(depth<3||budget<3)return false;
        // Meet in the middle at a decomposition into two binary expressions.
        for(int k:index.filled){
            Num x=index.key[k];int i=pick(x);
            if(i<0)continue;
            inverse(t,x,p.cap,[&](Num y,char op,bool rev){
                int j=pick(y);
                if(j<0||has(y)||has(x)||x==y)return;
                candidates.push_back({v,join(m,m+1,op,rev),
                    {index.pool[i].r,index.pool[j].r},2});
            });
            if(candidates.size()>60)break;
        }
        if(!candidates.empty()&&test())return true;
        // Three-step chains include exact division with either operand fixed.
        for(int a=0;a<m;++a)if(!blocked[a]){
            inverse(t,g.vals[a],p.cap,[&](Num x,char op,bool rev){
                if(has(x))return;
                Num root=Num(sqrtl((long double)x));
                if(root*root==x&&!has(root)){
                    int q=pick(root);
                    if(q>=0)candidates.push_back({v,join(a,m+1,op,rev),
                        {index.pool[q].r,Node{m,m,'*'}},2});
                }
                for(int b=0;b<m;++b)if(!blocked[b]){
                    inverse(x,g.vals[b],p.cap,[&](Num y,char op2,bool rev2){
                        int j=pick(y);
                        if(j<0||has(y)||y==x)return;
                        candidates.push_back({v,join(a,m+1,op,rev),
                            {index.pool[j].r,join(b,m,op2,rev2)},2});
                    });
                }
            });
            if(candidates.size()>60)break;
        }
        return !candidates.empty()&&test();
    }

    // Discover missing one-step values which would be useful to two different
    // subtrees. Consider both (h op a) op b and h op (a op b) as well as h op a.
    // A single new helper can pay for itself only when both branches change.
    struct Proposal { int v; Node r, inner; int size; };
    bool joint(Plan& g) {
        int m=g.m;
        vector<vector<Proposal>> table(index.key.size());
        vector<int> touched;
        auto add=[&](Num h,Proposal cand){
            int k=index.slot(h);
            if(!index.key[k] || g.ids.count(h))return;
            auto &vec=table[k];
            if(vec.empty())touched.push_back(k);
            if(vec.size()<40)vec.push_back(cand);
        };
        vector<int> todo=g.order;
        shuffle(todo.begin(),todo.end(),rng);
        for (int v:todo) {
            int old=cut(g,v);
            if(old<2)continue;
            Num t=g.vals[v];
            for(int a=0;a<m;a++)if(!blocked[a]){
                inverse(t,g.vals[a],p.cap,[&](Num x,char op,bool rev){
                    if(index.find(x)>=0)add(x,{v,join(a,m,op,rev),{},1});
                    if(old<3||g.ids.count(x))return;
                    for(int b=0;b<m;++b)if(!blocked[b]){
                        inverse(x,g.vals[b],p.cap,[&](Num h,char op2,bool rev2){
                            if(index.find(h)>=0&&h!=x)
                                add(h,{v,join(a,m+1,op,rev),join(b,m,op2,rev2),2});
                        });
                    }
                });
            }
            if(old<3)continue;
            for(int k:index.filled){
                Num x=index.key[k];
                inverse(t,x,p.cap,[&](Num y,char op,bool rev){
                    if(index.find(y)<0 || x==y)return;
                    int i=pick(x);
                    if(i>=0&&!g.ids.count(x))
                        add(y,{v,join(m+1,m,op,rev),index.pool[i].r,2});
                });
            }
        }
        shuffle(touched.begin(),touched.end(),rng);
        for(int k:touched){
            auto &opts=table[k];
            if(opts.size()<2)continue;
            for(int i=0;i<int(opts.size());++i)for(int j=0;j<i;++j){
                auto a=opts[i],b=opts[j];
                if(a.v==b.v)continue;
                Node old=g.recipe[b.v];
                for(int h=index.head[k];h>=0;h=index.pool[h].next){
                    Node r=index.pool[h].r;
                    if(r.a==a.v||r.b==a.v||r.a==b.v||r.b==b.v)continue;
                    Change c{a.v,a.r,{r},1};
                    if(a.size==2)c.extra[c.k++]=a.inner;
                    if(b.size==2){
                        if(b.r.a==m+1)b.r.a=m+c.k;
                        if(b.r.b==m+1)b.r.b=m+c.k;
                        c.extra[c.k++]=b.inner;
                    }
                    g.recipe[b.v]=b.r;
                    if(applyChange(g,c,int(g.order.size())-1,35))return true;
                    g.recipe[b.v]=old;
                    if(b.size==2)break;
                }
            }
        }
        return false;
    }

    Graph run(int rounds, int depth) {
        Graph best=p.start;
        Plan g(p,best);
        if(!pack(g,g.order,40)&&!repack(g,rng,200000))return {};
        // Remove dead calculations even when a baseline ends in redundant work.
        vector<char> used(g.m);
        for(int i:g.goals)used[i]=1;
        for(int i=g.m-1;i>=g.n;--i)if(used[i]){
            used[g.recipe[i].a]=1;used[g.recipe[i].b]=1;
        }
        g.order.erase(remove_if(g.order.begin(),g.order.end(),
            [&](int i){return !used[i];}),g.order.end());
        g=Plan(p,g.exportGraph());
        best=g.exportGraph();
        for(int r=0;r<rounds;++r) {
            bool ties=r>0&&r+1<rounds;
            index.build(g,p.cap);
            if(depth>=4&&(r==0||r==rounds-1)&&joint(g)) {
                best=g.exportGraph();g=Plan(p,best);
                continue;
            }
            vector<int> todo=g.order;
            shuffle(todo.begin(),todo.end(),rng);
            for(int v:todo){
                if(v>=g.m)continue;
                int old=cut(g,v);
                if(old==1 && !ties)continue;
                if(old==1&&rng()%4)continue;
                int allowed=old-!ties;
                if(!revise(g,v,allowed,depth,ties))continue;
                auto trial=g.exportGraph();
                if(trial.size()<best.size())best=trial;
                g=Plan(p,trial);
                index.build(g,p.cap);
                // Node IDs have changed. Restart on the new graph.
                break;
            }
        }
        return best;
    }
};

int main(int argc,char **argv) {
    if(argc!=5)return 2;
    int rounds=stoi(argv[1]),depth=stoi(argv[2]),workers=stoi(argv[3]);
    unsigned seed=stoul(argv[4]);
    if(workers<1||rounds<1||depth<2||depth>4)return 2;
    vector<Puzzle> puzzles;
    Puzzle p;int n,k,m;
    while(cin>>p.id>>p.cap>>n>>k) {
        if(n<1||n>48||k<1||k>4096||p.cap<1||p.cap>1000000000000000000LL)return 2;
        p.seeds.resize(n);p.targets.resize(k);
        for(auto& v:p.seeds)cin>>v;
        for(auto& v:p.targets)cin>>v;
        if(!(cin>>m)||m<0||m>512)return 2;
        p.start.resize(m);
        for(auto &o:p.start){
            if(!(cin>>o.op>>o.a>>o.b)||o.a<=0||o.b<=0||o.a>p.cap||o.b>p.cap)return 2;
            if(o.op!='*'&&o.op!='+'&&o.op!='-'&&o.op!='/')return 2;
            if(o.op=='/'&&o.a%o.b)return 2;
            if(o.op=='*'&&Wide(o.a)*o.b>p.cap)return 2;
            o.v=value(o.op,o.a,o.b);
            if(o.v<1||o.v>p.cap)return 2;
        }
        puzzles.push_back(p);
    }
    int saved=0,count=0;
    double then=omp_get_wtime();
    #pragma omp parallel for schedule(dynamic) num_threads(workers) reduction(+:saved,count)
    for(int i=0;i<int(puzzles.size());++i){
        const Puzzle &q=puzzles[i];
        auto best=Search(q,seed+i).run(rounds,depth);
        if(best.empty())continue;
        saved+=int(q.start.size()-best.size());++count;
        ostringstream line;
        line<<q.id<<" "<<best.size();
        for(auto o:best)line<<" "<<o.op<<" "<<o.a<<" "<<o.b;
        #pragma omp critical
        {cout<<line.str()<<"\n";}
    }
    cerr<<"Graphs "<<count<<" saved "<<saved<<" elapsed "<<omp_get_wtime()-then<<" s\n";
}
