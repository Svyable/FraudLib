# Open cubic B-spline basis with 26 equally spaced internal knots.
t <- seq(0,.3,length.out=60)
B <- unname(splines::bs(t,df=30,intercept=TRUE,knots=seq(0,.3,length.out=28)[2:27]))
stopifnot(max(abs(rowSums(B)-1))<1e-12)
set.seed(1000)
means <- lapply(c(.2,.4),function(v) drop(B%*%rnorm(30,sd=sqrt(v))))
n <- c(40,80)
fixed <- list()
noise <- numeric(2)
for(s in 1:2){
  A <- B %*% matrix(rnorm(60),30,2)
  C <- tcrossprod(A)
  noise[s] <- sqrt(sum(diag(C))/120)
  fixed[[s]] <- MASS::mvrnorm(n[s],means[[s]],C)
}
for(i in 1:100){
  set.seed(i)
  Y <- lapply(1:2,function(s) fixed[[s]] + matrix(rnorm(n[s]*60,sd=noise[s]),n[s]))
  writeBin(c(B,Y[[1]],Y[[2]]),sprintf("input%d.bin",i),endian="little")
}
print(noise)
print(sessionInfo())
