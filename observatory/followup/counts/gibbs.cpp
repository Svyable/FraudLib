// Independent implementation of the BMGFFM A3 transition with C inputs.
// All matrices are column-major. No thinning or early termination.
#include <Eigen/Dense>
#include <random>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
using namespace Eigen;
using M=MatrixXd;
using V=VectorXd;
std::mt19937_64 rng;
double uniform(){return std::generate_canonical<double,53>(rng);}
double normal(){static std::normal_distribution<double> d;return d(rng);}
double gam(double a,double rate){return std::gamma_distribution<double>(a,1/rate)(rng);}
M noise(int n,int p){M z(n,p);for(auto &x:z.reshaped())x=normal();return z;}
M B(60,30), G, U, penalty;
V lambda;
struct Factor{
  M L=noise(30,10), X;
  V g=L.colwise().mean().transpose(),scale=g.cwiseAbs(),theta=V::Ones(10);
  double alpha=gam(2,1), logtail=0;
  int z[10], count=9;
  Factor(){X=L*g.cwiseInverse().asDiagonal();for(int &v:z)v=9;}
  void shrink(int id){
    for(int j=0;j<10;j++) scale(j)=1/gam(10.5,30+.5*g(j)*g(j)/theta(j));
    if(id)alpha=gam(11,1-logtail);
    double w[10],tail=1;
    logtail=0;
    for(int j=0;j<9;j++){
      int eq=0,gt=0;
      for(auto k:z){eq+=k==j;gt+=k>j;}
      double a=gam(1+eq,1),b=gam(alpha+gt,1),v=a/(a+b);
      w[j]=v*tail;tail*=1-v;
      logtail+=log(v==1?.001:1-v);
    }
    w[9]=tail;
    if(!id)alpha=gam(11,1-logtail);
    count=0;
    for(int j=0;j<10;j++){
      // Upstream samples the last group-specific allocation only for group 2.
      if(j==9 && id==1){theta(j)=.001;continue;}
      auto density=[&](double t){return pow(1+g(j)*g(j)/(54*t),-10.5)/sqrt(t);};
      double spike=density(.001),slab=density(1),cum[10],total=0;
      for(int k=0;k<10;k++)cum[k]=total+=w[k]*(j==9?1:(k<=j?spike:slab));
      double r=uniform()*total;
      z[j]=0;while(z[j]<9 && r>=cum[z[j]])++z[j];
      count+=z[j]>j;
      theta(j)=z[j]>j?1:.001;
    }
  }
};
struct Group{
  int n; M Y,H,P,C; V avg,beta; double var,bvar;
  Group(int n):n(n),Y(n,60),H(noise(n,10)),P(noise(n,10)){}
  void center(){C=Y.rowwise()-(B*beta).transpose();}
  double rss(const Factor& f,const Factor& p){
    return (C-(H*f.L.transpose()+P*p.L.transpose())*B.transpose()).squaredNorm();
  }
  void init(Factor &f, Factor &p){
    avg=Y.colwise().mean().transpose();bvar=1/gam(1,1);
    beta=(G+penalty/(n*bvar)).llt().solve(B.transpose()*avg);
    center();var=rss(f,p)/(60*n);
  }
  void step(Factor &f,Factor &p){
    M a(30,20);a<<f.L,p.L;
    M A=B*a, Q=A*A.transpose();Q.diagonal().array()+=var;
    M R=Q.llt().solve(B);
    M D=n*R.transpose()*B+penalty/bvar;
    LLT<M> chol(D);
    if(chol.info()!=Success)throw std::runtime_error("beta precision");
    beta=chol.solve(n*R.transpose()*avg)+chol.matrixU().solve(noise(30,1));
    center();var=1/gam(30*n,.5*rss(f,p));
    bvar=1/gam(16,1+.5*beta.dot(penalty*beta));
  }
};

// Precision of vec(X) is I + (diag(g) A diag(g)) tensor G.
// Diagonalize the two small Gram matrices instead of a 300x300 inverse.
void update(int id, Factor *f,Group *y){
  Factor &p=f[id];
  int lo=id?id-1:0,hi=id?id:2;
  M A=M::Zero(10,10),D=M::Zero(30,10),F[2];
  for(int s=lo;s<hi;s++){
    auto &b=y[s];M &h=id?b.P:b.H;
    M &other=id?b.H:b.P;
    F[s]=b.C*B-other*(f[id?0:s+1].L.transpose()*G);
    A.noalias()+=h.transpose()*h/b.var;
    D.noalias()+=F[s].transpose()*h/b.var;
  }
  M signs=p.X.unaryExpr([](double x){return uniform()<1/(1+exp(-2*x))?1.:-1.;});
  SelfAdjointEigenSolver<M> eig(p.g.asDiagonal()*A*p.g.asDiagonal());
  const M &Vt=eig.eigenvectors();
  M d=lambda*eig.eigenvalues().transpose();d.array()+=1;
  M mu=U.transpose()*(D*p.g.asDiagonal()+signs)*Vt;
  M draw=mu.cwiseQuotient(d)+noise(30,10).cwiseQuotient(d.cwiseSqrt());
  p.X=U*draw*Vt.transpose();
  M R=(p.X.transpose()*G*p.X).cwiseProduct(A);
  V cross=(p.X.transpose()*D).diagonal();
  for(int j=0;j<10;j++){
    double v=1/(R(j,j)+1/(p.theta(j)*p.scale(j)));
    p.g(j)=v*(cross(j)-R.row(j).dot(p.g)+R(j,j)*p.g(j))+sqrt(v)*normal();
  }
  V norm=p.X.cwiseAbs().colwise().mean().transpose();
  p.X=p.X*norm.cwiseInverse().asDiagonal();
  p.g.array()*=norm.array();p.L=p.X*p.g.asDiagonal();
  for(int s=lo;s<hi;s++){
    auto &b=y[s];M &h=id?b.P:b.H;
    M Q=p.L.transpose()*G*p.L;
    Q.diagonal().array()+=b.var;
    LLT<M> ch(Q);
    if(ch.info()!=Success)throw std::runtime_error("score precision");
    h=(ch.solve(p.L.transpose()*F[s].transpose())+
       sqrt(b.var)*ch.matrixU().solve(noise(10,b.n))).transpose();
  }
  p.shrink(id);
}
int main(int argc,char**argv){
  if(argc!=2)return 2;
  int id=std::stoi(argv[1]);rng.seed(100000+id);
  Factor f[3];Group y[]={Group(40),Group(80)};
  std::ifstream in("input"+std::to_string(id)+".bin",std::ios::binary);
  auto read=[&](M& a){in.read((char*)a.data(),a.size()*8);if(!in)throw std::runtime_error("input");};
  read(B);G=B.transpose()*B;
  SelfAdjointEigenSolver<M> e(G);U=e.eigenvectors();lambda=e.eigenvalues();
  penalty=M::Zero(30,30);
  penalty.diagonal().setConstant(2.00001);
  penalty(0,0)=penalty(29,29)=1.00001;
  penalty.diagonal(1).setConstant(-1);penalty.diagonal(-1).setConstant(-1);
  for(int s=0;s<2;s++){read(y[s].Y);y[s].init(f[0],f[s+1]);}
  std::map<int,int> hist,early,late;
  for(int it=2;it<=20000;it++){
    for(int s=0;s<2;s++)y[s].step(f[0],f[s+1]);
    for(int k=0;k<3;k++)update(k,f,y);
    if(it>10000){
      int code=100*f[0].count+10*f[1].count+f[2].count;
      hist[code]++;(it<=15000?early:late)[code]++;
    }
  }
  auto mode=[](auto &h){int best=-1,n=0;for(auto [k,v]:h)if(v>n){n=v;best=k;}return best;};
  std::ostringstream out;
  out<<"FIT "<<id<<" "<<mode(hist)<<" "<<mode(early)<<" "<<mode(late);
  for(auto [k,v]:hist)out<<" "<<k<<":"<<v;
  std::cout<<out.str()<<std::endl;
}
