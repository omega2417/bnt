function [a2, a3, a4] = hb_coeffs(c1, c2, c3, m, j, alpha, beta)
%HB_COEFFS  Taylor coefficients of f in R^alpha_{m,j}(beta) from p in P, eq. (18):
%       a_n = (1 - beta) * c_{n-1} / (n * Phi_n^alpha),   n = 2, 3, 4.
q  = hb_ratios(m, j);
a2 = (1 - beta) * c1 / (2 * q.Phi2 ^ alpha);
a3 = (1 - beta) * c2 / (3 * q.Phi3 ^ alpha);
a4 = (1 - beta) * c3 / (4 * q.Phi4 ^ alpha);
end
