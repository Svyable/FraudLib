# Rscript scenario.R /path/to/clean/BMGFFM [first] [last]
# Run shards in separate working directories. This is an independent
# reconstruction with explicit RNG streams, not original simulation output.
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args) %in% c(1,3))
root <- normalizePath(args[1], mustWork=TRUE)
git <- function(...) system2("git", c("-C", shQuote(root), ...), stdout=TRUE)
stopifnot(identical(git("rev-parse", "HEAD"), "526dadac41cf017a08fdd390261bed1519748f81"),
          !length(git("status", "--porcelain")))
for (file in c("simu_study_data_generation_function","GibbsSampler_function","helper_functions"))
  source(file.path(root, paste0("BMGFFM_",file,".R")))
S <- 2L
n_s <- c(40L,80L)
j_tot <- 60L
r_tot <- 30L
t <- seq(0,0.3,length.out=j_tot)
runs <- 20000L
burnin <- 10000L
fixed <- simulate_fixed(1000L,S,n_s,j_tot,r_tot,c(2L,2L),0L,t,c(0.2,0.4),2)
stopifnot(all(fixed$shared_cov_True == 0))
ids <- if (length(args)==3) seq.int(as.integer(args[2]),as.integer(args[3])) else 1:100
stopifnot(all(ids %in% 1:100))
one <- function(i) {
  y <- generate_dataset(fixed,n_s,j_tot,S,seed=i)
  set.seed(100000L+i)
  fit <- BMGFFM(y,runs,burnin,r_tot,10,30,0.001,10,30,0.001)
  draws <- fit$active_combinations.m
  stopifnot(length(draws)==10000L, all(lengths(draws)==3L))
  tab <- table(vapply(draws, function(x) paste(x,collapse=","), character(1)))
  stopifnot(sum(tab)==10000L)
  list(combination_table=tab)
}
results <- lapply(ids, function(i) {
  item <- one(i)
  saveRDS(item,sprintf("C-%03d.rds",i))
  item
})
if (identical(ids,1:100)) print(summarize_factors(results))
print(sessionInfo())
