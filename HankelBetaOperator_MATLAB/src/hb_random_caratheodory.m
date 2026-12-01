function [c1, c2, c3, theta, w] = hb_random_caratheodory(N)
%HB_RANDOM_CARATHEODORY  Random Caratheodory functions via Herglotz measures.
%   Every p in P is p(z) = int (1+e^{it}z)/(1-e^{it}z) dnu(t) for a probability
%   measure nu, hence c_k = 2 * int e^{ikt} dnu(t).  We draw N discrete
%   measures with K = 1..5 atoms (K uniform), angles uniform on [0,2*pi) and
%   Dirichlet weights whose concentration is 0.2, 1 or 5 (chosen uniformly).
%   Outputs: c1,c2,c3 (N-by-1 complex), atoms theta and weights w (N-by-5;
%   weights of unused atoms are zero).
Kmax  = 5;
K     = floor(Kmax * rand(N, 1)) + 1;
concs = [0.2; 1; 5];
conc  = concs(floor(3 * rand(N, 1)) + 1);
theta = 2 * pi * rand(N, Kmax);
g     = hb_gamrnd(repmat(conc, 1, Kmax));
mask  = repmat(1:Kmax, N, 1) <= repmat(K, 1, Kmax);
g     = g .* mask;
s     = sum(g, 2);
bad   = (s <= 0);                 % all weights underflowed (extremely rare)
g(bad, 1) = 1;  s(bad) = 1;
w     = g ./ repmat(s, 1, Kmax);
c1 = 2 * sum(w .* exp(1i * theta), 2);
c2 = 2 * sum(w .* exp(2i * theta), 2);
c3 = 2 * sum(w .* exp(3i * theta), 2);
end
