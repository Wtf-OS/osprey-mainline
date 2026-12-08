#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
 if ((argc != 2 && argc != 3) || (strcmp(argv[1],"/dev/wwan0at0") && strcmp(argv[1],"/dev/wwan0at1"))) return 2;
 if (argc == 3 && strcmp(argv[2], "network")) return 2;
 int fd=open(argv[1],O_RDWR|O_NONBLOCK); if(fd<0){perror("open");return 1;}
 const char *basic[]={"AT\r","AT+CGMR\r","AT+CPIN?\r"};
 const char *network[]={"AT+CFUN?\r","AT+CSQ\r","AT+CREG?\r","AT+CGREG?\r","AT+CEREG?\r","AT+COPS?\r"};
 const char **commands=argc==3 ? network : basic;
 unsigned count=argc==3 ? sizeof(network)/sizeof(network[0]) : sizeof(basic)/sizeof(basic[0]);
 for(unsigned i=0;i<count;i++) {
  printf("QUERY %s\n", commands[i]);
  size_t size=strlen(commands[i]);if(write(fd,commands[i],size)!=(ssize_t)size){perror("write");return 1;}
  struct pollfd p={.fd=fd,.events=POLLIN};
  for(unsigned tries=0;tries<8;tries++) {
   if(poll(&p,1,1500)<=0)break;
   char b[4096];ssize_t n=read(fd,b,sizeof(b));if(n<0){perror("read");return 1;}
   if(n>0)fwrite(b,1,n,stdout);
  }
 }
 close(fd);return 0;
}
