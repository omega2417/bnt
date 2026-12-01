function Phi = hb_phi(n, m, j)
%HB_PHI  Coefficient multipliers of the beta-type operator T_{m,j}, eq. (11).
%   Phi = HB_PHI(n, m, j) returns
%       Phi_n = B(m+n-1, j) / B(m, j) = (m)_{n-1} / (m+j)_{n-1}
%   for an array of indices n >= 1.  gammaln is used, so large n is safe.
Phi = exp(gammaln(m + n - 1) + gammaln(m + j) - gammaln(m) - gammaln(m + j + n - 1));
end
