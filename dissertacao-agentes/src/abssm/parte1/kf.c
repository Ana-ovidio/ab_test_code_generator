#include <math.h>
#include <string.h>
#define MX 12
/* filtro de Kalman com 2 observacoes por periodo, forma de Joseph */
double kf(int n,int m,const double*Y,const double*H,const double*T,const double*RQR,const double*C,
          double kappa,int descarte,double*a_out,double*P_out){
  double a[MX]={0},P[MX][MX]={{0}},t1[MX][MX],an[MX],K[MX][2],A[MX][MX],ll=0;
  for(int i=0;i<m;i++)P[i][i]=kappa;
  for(int t=0;t<n;t++){
    if(t>0){
      for(int i=0;i<m;i++){double s=0;for(int k=0;k<m;k++)s+=T[i*m+k]*a[k];an[i]=s;}
      memcpy(a,an,sizeof(a));
      for(int i=0;i<m;i++)for(int j=0;j<m;j++){double s=0;for(int k=0;k<m;k++)s+=T[i*m+k]*P[k][j];t1[i][j]=s;}
      for(int i=0;i<m;i++)for(int j=0;j<m;j++){double s=0;for(int k=0;k<m;k++)s+=t1[i][k]*T[j*m+k];P[i][j]=s+RQR[i*m+j];}
    }
    double v[2],PC[MX][2],F[2][2],Fi[2][2];
    for(int o=0;o<2;o++){double s=Y[2*t+o];for(int k=0;k<m;k++)s-=C[o*m+k]*a[k];v[o]=s;
      for(int i=0;i<m;i++){double q=0;for(int k=0;k<m;k++)q+=P[i][k]*C[o*m+k];PC[i][o]=q;}}
    for(int o=0;o<2;o++)for(int r=0;r<2;r++){double s=0;for(int k=0;k<m;k++)s+=C[o*m+k]*PC[k][r];F[o][r]=s+(o==r?H[2*t+o]:0);}
    double det=F[0][0]*F[1][1]-F[0][1]*F[1][0];
    if(!(det>0))return -INFINITY;
    Fi[0][0]=F[1][1]/det;Fi[1][1]=F[0][0]/det;Fi[0][1]=-F[0][1]/det;Fi[1][0]=-F[1][0]/det;
    for(int i=0;i<m;i++)for(int o=0;o<2;o++)K[i][o]=PC[i][0]*Fi[0][o]+PC[i][1]*Fi[1][o];
    for(int i=0;i<m;i++)a[i]+=K[i][0]*v[0]+K[i][1]*v[1];
    for(int i=0;i<m;i++)for(int j=0;j<m;j++)A[i][j]=(i==j)-K[i][0]*C[j]-K[i][1]*C[m+j];
    for(int i=0;i<m;i++)for(int j=0;j<m;j++){double s=0;for(int k=0;k<m;k++)s+=A[i][k]*P[k][j];t1[i][j]=s;}
    for(int i=0;i<m;i++)for(int j=0;j<m;j++){double s=0;for(int k=0;k<m;k++)s+=t1[i][k]*A[j][k];
      P[i][j]=s+K[i][0]*H[2*t]*K[j][0]+K[i][1]*H[2*t+1]*K[j][1];}
    if(t>=descarte)ll+=-0.5*(2*log(2*M_PI)+log(det)+v[0]*(Fi[0][0]*v[0]+Fi[0][1]*v[1])+v[1]*(Fi[1][0]*v[0]+Fi[1][1]*v[1]));
  }
  for(int i=0;i<m;i++){a_out[i]=a[i];for(int j=0;j<m;j++)P_out[i*m+j]=P[i][j];}
  return ll;
}
