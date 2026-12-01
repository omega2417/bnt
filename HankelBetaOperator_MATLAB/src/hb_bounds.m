function b = hb_bounds(m, j, alpha, beta, mu)
%HB_BOUNDS  Sharp bounds of Theorems 1-5 for the class R^alpha_{m,j}(beta).
%   b = HB_BOUNDS(m, j, alpha, beta, mu) returns a struct with fields
%     a2, a3, a4  - Theorem 1, eq. (24)
%     FS          - Theorem 2, eq. (25): |a3 - mu*a2^2|  (mu may be complex)
%     H2          - Theorem 3, eq. (27): |a2*a4 - a3^2|  (valid iff alpha >= alpha0)
%     Z           - Theorem 4, eq. (29): |a2*a3 - a4|
%     T2          - Theorem 5, eq. (30) with n = 2: |a2^2 - a3^2|
%     tau         - (9/8)*rho^alpha, the weight in Lemma 6
%     Balpha      - (1-beta)*sigma^alpha/3, the weight in Lemma 7
%     alpha0, alpha1, mu0, H2valid
%   alpha may be an array (all outputs are then arrays of the same size).
if nargin < 5, mu = 1; end
q  = hb_ratios(m, j);
P2 = q.Phi2 .^ alpha;  P3 = q.Phi3 .^ alpha;  P4 = q.Phi4 .^ alpha;
ob = 1 - beta;
b.a2 = ob ./ P2;
b.a3 = 2 * ob ./ (3 * P3);
b.a4 = ob ./ (2 * P4);
b.FS = b.a3 .* max(1, abs(1.5 * ob .* q.kappa .^ alpha .* mu - 1));
b.H2 = 4 * ob^2 ./ (9 * P3 .^ 2);
b.Balpha = ob .* q.sigma .^ alpha / 3;
b.Z  = ob ./ (4 * P4) .* max(2, 8 * b.Balpha - 2);
b.T2 = ob^2 * (1 ./ P2 .^ 2 + 4 ./ (9 * P3 .^ 2));
b.tau     = 9/8 * q.rho .^ alpha;
b.alpha0  = q.alpha0;
b.alpha1  = log(3 / (2 * ob)) / log(q.sigma);
b.mu0     = 4 ./ (3 * ob .* q.kappa .^ alpha);
b.H2valid = alpha >= q.alpha0;
end
