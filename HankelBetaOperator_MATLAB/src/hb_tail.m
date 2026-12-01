function [E, Nmin] = hb_tail(m, j, alpha, gam, beta, r, tol)
%HB_TAIL  A priori truncation bound E_N(r) of Corollary 3, eq. (31).
%   E(N) = 2*(1-beta) * sum_{n > N} Phi_n^(gam-alpha) * r^n / n,  N = 1, 2, ...
%   Nmin is the smallest N with E(N) <= tol (guaranteed stopping rule).
%   The infinite sum is cut where the terms are below 1e-40.
if nargin < 7, tol = 1e-6; end
nmax = ceil(log(1e-40) / log(r)) + 2000;
n    = (2:nmax)';
logt = (gam - alpha) * (gammaln(m + n - 1) + gammaln(m + j) - gammaln(m) ...
        - gammaln(m + j + n - 1)) + n * log(r) - log(n);
t    = 2 * (1 - beta) * exp(logt);
tailFrom = flipud(cumsum(flipud(t)));      % tailFrom(k) = sum_{n >= k+1} t_n
E    = tailFrom;                           % E(N) = sum_{n >= N+1},  N = 1..nmax-1
Nmin = find(E <= tol, 1, 'first');
end
