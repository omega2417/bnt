function chk = hb_sec1_operator(cfg, chk)
%HB_SEC1_OPERATOR  Section 2.2 of the paper: the operator T_{m,j} and its powers.
%   * Table 1 (multipliers, ratios kappa/rho/sigma, threshold alpha0)
%   * check of Proposition 1(i): integral (10) = multiplier series (11)
%   * check of the asymptotics Phi_n ~ Gamma(m+j)/Gamma(m) * n^(-j)
%   * Figure A1: the multipliers and their real powers
S = hb_style();
fprintf('\n=== 1. The beta-type operator T_{m,j} and its fractional powers ===\n');
fprintf(['   T_{m,j} f(z) = 1/B(m,j) * int_0^1 t^(m-2) (1-t)^(j-1) f(tz) dt  multiplies the n-th\n' ...
         '   Taylor coefficient by Phi_n = (m)_{n-1}/(m+j)_{n-1}.  Its real power T^alpha multiplies\n' ...
         '   by Phi_n^alpha: alpha > 0 integrates, alpha < 0 differentiates (Riemann-Liouville type).\n\n']);

% ---- Table 1 ---------------------------------------------------------
pairs = cfg.pairsTable1;
paper = [0.5000 0.3333 0.2500 1.3333 0.8889 1.5000 -1.4425;
         0.6667 0.5000 0.4000 1.1250 0.9375 1.2000 -2.6325;
         0.3333 0.1667 0.1000 1.5000 0.8333 1.8000 -0.9319;
         0.2500 0.1250 0.0781 2.0000 0.8000 2.5000 -0.7614;
         0.6000 0.4000 0.2857 1.1111 0.9333 1.1905 -2.4626];
T = zeros(size(pairs, 1), 7);  rows = cell(size(pairs, 1), 9);
fprintf('   Table 1.  (m,j)        Phi2     Phi3     Phi4    kappa     rho     sigma    alpha0\n');
for i = 1:size(pairs, 1)
    q = hb_ratios(pairs(i, 1), pairs(i, 2));
    T(i, :) = [q.Phi2 q.Phi3 q.Phi4 q.kappa q.rho q.sigma q.alpha0];
    fprintf('             (%3.1f,%3.1f)  %8.4f %8.4f %8.4f %8.4f %8.4f %8.4f %9.4f\n', pairs(i, :), T(i, :));
    rows(i, :) = [{pairs(i, 1), pairs(i, 2)}, num2cell(T(i, :))];
end
hb_write_csv(cfg, 'table1_multipliers', 'm,j,Phi2,Phi3,Phi4,kappa,rho,sigma,alpha0', rows);
chk = hb_check(chk, 'Table 1 (multipliers, ratios, alpha0) vs paper', T, paper, 5.1e-5);

% ---- Proposition 1(i): quadrature of (10) against the series (11) ----
% Test function f(z) = z/(1-z)^2 (Koebe, a_n = n).  With f(w) = w*g(w) and the
% substitution t = u^2 the integrand is smooth at u = 0 for every m >= 1/2.
g    = @(w) 1 ./ (1 - w) .^ 2;
zs   = [0.5, -0.6 + 0.3i, 0.2 - 0.7i, 0.85i];
nn   = (1:4000)';
worst = 0;
for i = 1:size(pairs, 1)
    m = pairs(i, 1);  j = pairs(i, 2);
    Phi = hb_phi(nn, m, j);
    for z = zs
        w   = @(u) 2 * u .^ (2 * m - 1) .* (1 - u .^ 2) .^ (j - 1);
        fr  = @(u) w(u) .* real(z * g(u .^ 2 * z));
        fi  = @(u) w(u) .* imag(z * g(u .^ 2 * z));
        Iq  = (integral(fr, 0, 1, 'RelTol', 1e-12, 'AbsTol', 1e-13) ...
               + 1i * integral(fi, 0, 1, 'RelTol', 1e-12, 'AbsTol', 1e-13)) / beta(m, j);
        Is  = sum(Phi .* nn .* z .^ nn);
        worst = max(worst, abs(Iq - Is));
    end
end
chk = hb_check(chk, 'Prop. 1(i): integral (10) = series (11), 5 pairs x 4 points', worst, 0, 1e-8);

% ---- Asymptotics Phi_n ~ Gamma(m+j)/Gamma(m) n^(-j) -------------------
n  = 1e6;  rel = zeros(size(pairs, 1), 1);
for i = 1:size(pairs, 1)
    m = pairs(i, 1);  j = pairs(i, 2);
    rel(i) = hb_phi(n, m, j) / (exp(gammaln(m + j) - gammaln(m)) * n ^ (-j)) - 1;
end
chk = hb_check(chk, 'Stirling asymptotics of Phi_n at n = 1e6 (relative)', rel, 0, 1e-5);

% ---- Figure A1 --------------------------------------------------------
fig = hb_figure(cfg, 'A1 multipliers', [1000 420]);
ax = subplot(1, 2, 1);  hold(ax, 'on');
n = unique(round(logspace(0, 3, 60)));
h = zeros(1, 4);  lab = cell(1, 4);
for i = 1:4
    m = pairs(i, 1);  j = pairs(i, 2);
    h(i) = loglog(ax, n, hb_phi(n, m, j), 'LineStyle', S.ls{i}, 'Color', S.col(i, :), 'LineWidth', S.lw);
    loglog(ax, n(20:end), exp(gammaln(m + j) - gammaln(m)) * n(20:end) .^ (-j), ':', 'Color', S.ink2, 'LineWidth', 0.8);
    lab{i} = sprintf('(m,j) = (%g,%g)', m, j);
end
set(ax, 'XScale', 'log', 'YScale', 'log');
hb_axes(ax, 'n', '\Phi_n(m,j)', '(a) \Phi_n and its asymptote \Gamma(m+j)/\Gamma(m) n^{-j} (dotted)');
legend(h, lab, 'Location', 'southwest');

ax = subplot(1, 2, 2);  hold(ax, 'on');
alphas = [-1 -0.5 0 0.5 1 2];
n = 1:30;  h = zeros(1, numel(alphas));  lab = cell(1, numel(alphas));
for k = 1:numel(alphas)
    h(k) = semilogy(ax, n, hb_phi(n, 1, 1) .^ alphas(k), 'LineStyle', S.ls{k}, 'Marker', S.mk{k}, ...
                    'MarkerSize', 3.5, 'Color', S.col(k, :), 'LineWidth', 1.2);
    lab{k} = sprintf('\\alpha = %g', alphas(k));
end
set(ax, 'YScale', 'log');  axis(ax, [0 30 1e-3 1e5]);
hb_axes(ax, 'n', '\Phi_n^{\alpha}', '(b) \Phi_n^{\alpha}, (m,j) = (1,1): \alpha>0 integrates, \alpha<0 differentiates');
legend(h, lab, 'Location', 'northwest');
hb_savefig(fig, cfg, 'figA1_multipliers');
end
