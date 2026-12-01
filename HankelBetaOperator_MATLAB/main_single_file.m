%% SINGLE-FILE VERSION (auto-generated from main.m + src/*.m; do not edit by hand)
% Everything is in this one file: paste it into MATLAB (R2016b or newer) or MATLAB Online
% and press Run.  The functions of src/ are appended below as local functions.
%% ONE-CELL REPRODUCTION  --  press Run (F5) or Ctrl+Enter in this cell
% Second Hankel determinant and Fekete-Szego problem for analytic functions
% associated with a fractional power of a beta-type integral operator
% (F. O. Salman).  MATLAB companion code: recomputes every table and figure of
% the paper, prints an explanation of each step, and compares the numbers with
% the values printed in the manuscript.
%
%   Output:  results/figures/*.png,  results/tables/*.csv,  results/run_log.txt
%   Needs :  base MATLAB only (R2016b or newer; also runs in GNU Octave >= 7).
%   Time  :  about 1-3 minutes.
clear; close all; clc;

cfg.seed        = 2026;       % random seed used in the paper
cfg.N           = 2e5;        % number of random Caratheodory functions (Section 5.2)
cfg.nStarts     = 80;         % Nelder-Mead starting points per tau (Lemma 6 check)
cfg.showFigures = true;       % false: draw off-screen, only save PNG files
cfg.saveFigures = true;
cfg.pairsTable1 = [1 1; 2 1; 1 2; 0.5 1.5; 3 2];   % (m,j): Alexander, Libera, ...

if ~isempty(getenv('HB_HEADLESS')), cfg.showFigures = false; end      % batch runs
if ~isempty(getenv('HB_QUICK')),    cfg.N = 2e4;  cfg.nStarts = 6; end % smoke test

root = fileparts(mfilename('fullpath'));
if isempty(root), root = pwd; end
if exist(fullfile(root, 'src'), 'dir'), addpath(fullfile(root, 'src')); end
cfg.outdir = fullfile(root, 'results');
if ~exist(fullfile(cfg.outdir, 'figures'), 'dir'), mkdir(fullfile(cfg.outdir, 'figures')); end
if ~exist(fullfile(cfg.outdir, 'tables'),  'dir'), mkdir(fullfile(cfg.outdir, 'tables'));  end
logfile = fullfile(cfg.outdir, 'run_log.txt');
if exist(logfile, 'file'), diary off; delete(logfile); end
diary(logfile);

fprintf('Hankel / Fekete-Szego bounds for the class R^alpha_{m,j}(beta) -- reproduction run\n');
fprintf('seed = %d,  N = %d,  Nelder-Mead starts = %d\n', cfg.seed, cfg.N, cfg.nStarts);
tStart = tic;
chk = struct('label', {}, 'err', {}, 'tol', {}, 'ok', {});

chk = hb_sec1_operator(cfg, chk);       % Sec. 2.2  operator, multipliers, Table 1
chk = hb_sec2_class(cfg, chk);          % Sec. 2.3  the class and its extremal maps
chk = hb_sec3_lemmas(cfg, chk);         % Sec. 3    Lemmas 6-7, Figure 3
chk = hb_sec4_bounds(cfg, chk);         % Sec. 4    Theorems 1-5, Table 2, Figures 1-2
chk = hb_sec5_montecarlo(cfg, chk);     % Sec. 5.2  Monte Carlo, Table 3, Figure 4
chk = hb_sec6_applications(cfg, chk);   % Sec. 6    Tables 4-5, truncation, admissibility

nOK = sum([chk.ok]);
fprintf('\n=== SUMMARY: %d of %d reproducibility checks passed (%.1f s) ===\n', nOK, numel(chk), toc(tStart));
for k = find(~[chk.ok])
    fprintf('   FAILED: %s (deviation %.3g, tolerance %.1g)\n', chk(k).label, chk(k).err, chk(k).tol);
end
fprintf('Output: results/figures (PNG), results/tables (CSV), results/run_log.txt\n');
diary off;


%% ===================== local functions (copies of src/*.m) =====================

function hb_axes(ax, xl, yl, ttl)
%HB_AXES  Apply the shared axes style (recessive grid, labels, title).
S = hb_style();
set(ax, 'FontSize', S.fs, 'Box', 'on', 'XColor', S.ink2, 'YColor', S.ink2, ...
        'GridColor', S.grid, 'GridAlpha', 1, 'Layer', 'bottom');
grid(ax, 'on');
xlabel(ax, xl, 'Color', S.ink);
ylabel(ax, yl, 'Color', S.ink);
if nargin > 3 && ~isempty(ttl)
    title(ax, ttl, 'Color', S.ink, 'FontWeight', 'normal', 'FontSize', S.fs + 1);
end
end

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

function [c1, c2, c3] = hb_c_from_param(c, x, zeta)
%HB_C_FROM_PARAM  Libera-Zlotkiewicz parametrization of (c1,c2,c3), Lemma 2.
%   For c in [0,2] and x, zeta in the closed unit disk, with d = 4 - c^2:
%       2*c2 = c^2 + d*x
%       4*c3 = c^3 + 2*c*d*x - c*d*x^2 + 2*d*(1 - |x|^2)*zeta
d  = 4 - c .^ 2;
c1 = c;
c2 = (c .^ 2 + d .* x) / 2;
c3 = (c .^ 3 + 2 * c .* d .* x - c .* d .* x .^ 2 + 2 * d .* (1 - abs(x) .^ 2) .* zeta) / 4;
end

function chk = hb_check(chk, label, value, reference, tol)
%HB_CHECK  Record one reproducibility check: |value - reference| <= tol.
err = max(abs(value(:) - reference(:)));
ok  = err <= tol;
k   = numel(chk) + 1;
chk(k).label = label;
chk(k).err   = err;
chk(k).tol   = tol;
chk(k).ok    = ok;
tag = 'FAIL';
if ok, tag = 'ok  '; end
fprintf('   [%s] %-58s max dev = %.3g (tol %.1g)\n', tag, label, err, tol);
end

function [a2, a3, a4] = hb_coeffs(c1, c2, c3, m, j, alpha, beta)
%HB_COEFFS  Taylor coefficients of f in R^alpha_{m,j}(beta) from p in P, eq. (18):
%       a_n = (1 - beta) * c_{n-1} / (n * Phi_n^alpha),   n = 2, 3, 4.
q  = hb_ratios(m, j);
a2 = (1 - beta) * c1 / (2 * q.Phi2 ^ alpha);
a3 = (1 - beta) * c2 / (3 * q.Phi3 ^ alpha);
a4 = (1 - beta) * c3 / (4 * q.Phi4 ^ alpha);
end

function fig = hb_figure(cfg, name, wh)
%HB_FIGURE  Create a white figure of size wh = [width height] in pixels.
vis = 'on';
if ~cfg.showFigures, vis = 'off'; end
fig = figure('Name', name, 'Color', 'w', 'Visible', vis, ...
             'Position', [60 60 wh(1) wh(2)], ...
             'PaperPositionMode', 'auto');
end

function g = hb_gamrnd(a)
%HB_GAMRND  Gamma(a,1) random numbers, elementwise shape a > 0.
%   Marsaglia-Tsang (2000) squeeze method, vectorized; for a < 1 the identity
%   Gamma(a) = Gamma(a+1) * U^(1/a) is used.  Needs only rand/randn, so no
%   Statistics Toolbox is required.
sz = size(a);  a = a(:);
boost = a < 1;
ae = a;  ae(boost) = a(boost) + 1;
d = ae - 1/3;  c = 1 ./ sqrt(9 * d);
g = zeros(size(a));
todo = (1:numel(a))';
while ~isempty(todo)
    x = randn(numel(todo), 1);
    v = (1 + c(todo) .* x) .^ 3;
    u = rand(numel(todo), 1);
    ok = v > 0;
    ok(ok) = log(u(ok)) < 0.5 * x(ok) .^ 2 + d(todo(ok)) .* (1 - v(ok) + log(v(ok)));
    g(todo(ok)) = d(todo(ok)) .* v(ok);
    todo = todo(~ok);
end
nb = sum(boost);
if nb > 0
    g(boost) = g(boost) .* rand(nb, 1) .^ (1 ./ a(boost));
end
g = reshape(g, sz);
end

function Phi = hb_phi(n, m, j)
%HB_PHI  Coefficient multipliers of the beta-type operator T_{m,j}, eq. (11).
%   Phi = HB_PHI(n, m, j) returns
%       Phi_n = B(m+n-1, j) / B(m, j) = (m)_{n-1} / (m+j)_{n-1}
%   for an array of indices n >= 1.  gammaln is used, so large n is safe.
Phi = exp(gammaln(m + n - 1) + gammaln(m + j) - gammaln(m) - gammaln(m + j + n - 1));
end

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

function q = hb_ratios(m, j)
%HB_RATIOS  Multipliers Phi_2..Phi_4, ratios (15) and the Hankel threshold (26).
%   q.kappa = Phi_3/Phi_2^2,  q.rho = Phi_3^2/(Phi_2*Phi_4),
%   q.sigma = Phi_4/(Phi_2*Phi_3),  q.alpha0 = ln(32/27)/ln(rho) < 0.
q.Phi2   = hb_phi(2, m, j);
q.Phi3   = hb_phi(3, m, j);
q.Phi4   = hb_phi(4, m, j);
q.kappa  = (m + 1) .* (m + j) ./ (m .* (m + j + 1));
q.rho    = (m + 1) .* (m + j + 2) ./ ((m + 2) .* (m + j + 1));
q.sigma  = (m + 2) .* (m + j) ./ (m .* (m + j + 2));
q.alpha0 = log(32/27) ./ log(q.rho);
end

function hb_savefig(fig, cfg, name)
%HB_SAVEFIG  Save a figure as PNG (200 dpi) into results/figures.
if ~cfg.saveFigures, return; end
file = fullfile(cfg.outdir, 'figures', [name '.png']);
print(fig, file, '-dpng', '-r200');
fprintf('   [figure saved] results/figures/%s.png\n', name);
end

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

function chk = hb_sec2_class(cfg, chk)
%HB_SEC2_CLASS  Section 2.3: the class R^alpha_{m,j}(beta) and its extremal maps.
%   f belongs to the class iff Re (T^alpha f)'(z) > beta, i.e. iff
%   a_n = (1-beta) c_{n-1} / (n Phi_n^alpha) for a Caratheodory function p.
%   Figure A2 shows (a) Re (T^alpha f)' for a random member of the class and
%   (b-d) the images of circles |z| = r under the extremal function f_* for
%   alpha = -1, 0, 1 (for alpha > 0 the class contains non-univalent maps).
S = hb_style();
fprintf('\n=== 2. The class R^alpha_{m,j}(beta): bijection with Caratheodory functions ===\n');
fprintf(['   Every p in P gives exactly one f in the class through a_n = (1-beta) c_{n-1}/(n Phi_n^alpha),\n' ...
         '   so each extremal problem over the class is an extremal problem over P.\n\n']);

m = 1;  j = 1;  beta = 0.3;  alpha = 0.5;  N = 600;
hb_seed(cfg.seed + 1);
theta = 2 * pi * rand(1, 3);  w = [0.5 0.3 0.2];
n  = (2:N)';
ck = 2 * (exp(1i * (n - 1) * theta) * w');               % c_{n-1}
an = (1 - beta) * ck ./ (n .* hb_phi(n, m, j) .^ alpha);  % eq. (18)

% (T^alpha f)'(z) from the series of f versus the closed form beta + (1-beta) p(z)
[X, Y] = meshgrid(linspace(-0.9, 0.9, 181));
Z  = X + 1i * Y;  in = abs(Z) <= 0.9;
D  = ones(size(Z));
PhiA = hb_phi(n, m, j) .^ alpha;
for k = 1:numel(n)
    D = D + n(k) * PhiA(k) * an(k) * Z .^ (n(k) - 1);
end
Pz = zeros(size(Z));
for k = 1:3
    e = exp(1i * theta(k));
    Pz = Pz + w(k) * (1 + e * Z) ./ (1 - e * Z);
end
err = max(abs(D(in) - (beta + (1 - beta) * Pz(in))));
chk = hb_check(chk, '(T^alpha f)'' = beta + (1-beta) p on |z| <= 0.9 (series vs closed form)', err, 0, 1e-9);
chk = hb_check(chk, 'min Re (T^alpha f)'' > beta on |z| <= 0.9 (violation)', max(0, beta - min(real(D(in)))), 0, 0);

fig = hb_figure(cfg, 'A2 class', [1000 860]);
ax = subplot(2, 2, 1);
R = real(D);  R(~in) = NaN;
pcolor(ax, X, Y, log10(R - beta));  shading(ax, 'flat');  axis(ax, 'equal');  axis(ax, [-1 1 -1 1]);
hold(ax, 'on');  t = linspace(0, 2 * pi, 400);
plot(ax, cos(t), sin(t), '-', 'Color', S.ink2, 'LineWidth', 0.8);
colormap(ax, hb_seqmap());
cb = colorbar(ax);  ylabel(cb, 'log_{10}( Re (T^{\alpha}f)''(z) - \beta )');
hb_axes(ax, 'Re z', 'Im z', sprintf('(a) Re (T^{\\alpha}f)'' > \\beta = %.1f for a random f (m=j=1, \\alpha=%.1f)', beta, alpha));
grid(ax, 'off');

% images of circles under f_* with (T^alpha f_*)' = (1+z)/(1-z), beta = 0
alist = [-1 0 1];  rr = [0.3 0.5 0.7 0.85];
zc = exp(1i * linspace(0, 2 * pi, 1201));
n  = (2:1500)';
for q = 1:3
    ax = subplot(2, 2, q + 1);  hold(ax, 'on');
    an = 2 ./ (n .* hb_phi(n, 1, 1) .^ alist(q));
    h = zeros(1, numel(rr));  lab = cell(1, numel(rr));
    for k = 1:numel(rr)
        z  = rr(k) * zc;
        fz = z + (an .') * (repmat(z, numel(n), 1) .^ repmat(n, 1, numel(z)));
        h(k) = plot(ax, real(fz), imag(fz), 'LineStyle', S.ls{k}, 'Color', S.col(k, :), 'LineWidth', 1.3);
        lab{k} = sprintf('|z| = %.2f', rr(k));
    end
    axis(ax, 'equal');
    hb_axes(ax, 'Re f_*(z)', 'Im f_*(z)', sprintf('(%s) Image of circles under the extremal f_*,  \\alpha = %g', char('a' + q), alist(q)));
    if q == 1, legend(h, lab, 'Location', 'northeast'); end
end
hb_savefig(fig, cfg, 'figA2_class_and_extremal_maps');
fprintf(['   Reading the figure: (b) alpha = -1 (differential order): small coefficients, convex-looking images;\n' ...
         '   (c) alpha = 0: bounded turning, f_*(z) = -z - 2 log(1-z), univalent;  (d) alpha = 1: f_* = z + 2z^2/(1-z),\n' ...
         '   the image curves overlap themselves - membership does not imply univalence (Remark 1(d)).\n']);
end

function chk = hb_sec3_lemmas(cfg, chk)
%HB_SEC3_LEMMAS  Section 3: the two coefficient inequalities for Caratheodory functions.
%   Lemma 6: |tau c1 c3 - c2^2| <= 4 for all p in P  iff  0 < tau <= 4/3.
%   Lemma 7: |c3 - 2B c1 c2| <= 2 (B <= 1/2),  <= 8B - 2 (B >= 1/2).
%   Checks: identity (21) at random points, the witness (20), and numerical
%   suprema by multi-start Nelder-Mead.  Figure 3 of the paper + Lemma 7 panel.
S = hb_style();
fprintf('\n=== 3. Lemma 6 (Hankel weight tau) and Lemma 7 (Zalcman weight B) ===\n');
fprintf(['   The second Hankel determinant of f in the class equals a multiple of tau*c1*c3 - c2^2 with\n' ...
         '   tau = (9/8) rho^alpha.  Lemma 6 says the classical value 4 survives exactly for tau <= 4/3.\n\n']);
hb_seed(cfg.seed + 2);

% ---- identity (21) at random points ----------------------------------
K = 2000;  tau = 0.1 + 1.9 * rand(K, 1);
c = 2 * rand(K, 1);  x = sqrt(rand(K, 1)) .* exp(2i * pi * rand(K, 1));
zeta = sqrt(rand(K, 1)) .* exp(2i * pi * rand(K, 1));
[c1, c2, c3] = hb_c_from_param(c, x, zeta);
d   = 4 - c .^ 2;
lhs = 4 * (tau .* c1 .* c3 - c2 .^ 2);
rhs = (tau - 1) .* c .^ 4 + 2 * (tau - 1) .* c .^ 2 .* d .* x ...
      - d .* x .^ 2 .* (4 + (tau - 1) .* c .^ 2) + 2 * tau .* c .* d .* (1 - abs(x) .^ 2) .* zeta;
chk = hb_check(chk, 'Identity (21) at 2000 random points', lhs, rhs, 1e-12);

% ---- witness (20): c_n = 2 cos(n theta) -------------------------------
tw = [1.4 1.5 2];  vw = zeros(size(tw));  fw = zeros(size(tw));
for k = 1:numel(tw)
    th = acos(sqrt((3 * tw(k) - 4) / (8 * (tw(k) - 1))));
    cc = 2 * cos((1:3) * th);
    vw(k) = abs(tw(k) * cc(1) * cc(3) - cc(2) ^ 2);
    fw(k) = 4 + (3 * tw(k) - 4) ^ 2 / (4 * (tw(k) - 1));
end
chk = hb_check(chk, 'Witness (20) gives 4 + (3tau-4)^2/(4(tau-1)) for tau = 1.4, 1.5, 2', vw, fw, 1e-13);

% ---- numerical supremum for Lemma 6 -----------------------------------
taus = sort([linspace(0.1, 2, 20), 9/8, 4/3]);
formula6 = 4 * ones(size(taus));
ix = taus > 4/3;
formula6(ix) = 4 + (3 * taus(ix) - 4) .^ 2 ./ (4 * (taus(ix) - 1));
sup6 = zeros(size(taus));
fprintf('   Maximizing |tau c1 c3 - c2^2| for %d values of tau (%d Nelder-Mead starts each) ...\n', numel(taus), cfg.nStarts);
tic;
for k = 1:numel(taus)
    sup6(k) = hb_sup_functional('lemma6', taus(k), cfg.nStarts);
end
fprintf('   done in %.1f s.\n', toc);
chk = hb_check(chk, 'Lemma 6: numerical sup = piecewise formula, 22 values of tau', sup6, formula6, 1e-9);

% ---- numerical supremum for Lemma 7 -----------------------------------
Bs = [0 0.1 0.2 0.3 0.4 0.5 0.6 0.75 1 1.25 1.5 2];
formula7 = max(2, 8 * Bs - 2);
sup7 = zeros(size(Bs));
for k = 1:numel(Bs)
    sup7(k) = hb_sup_functional('lemma7', Bs(k), max(4, round(cfg.nStarts / 2)));
end
chk = hb_check(chk, 'Lemma 7: numerical sup = max(2, 8B-2), 12 values of B', sup7, formula7, 1e-9);

rows = [num2cell(taus'), num2cell(sup6'), num2cell(formula6'), num2cell(abs(sup6 - formula6)')];
hb_write_csv(cfg, 'lemma6_numerical_supremum', 'tau,numerical_sup,formula,abs_difference', rows);

% ---- Figure 3 (paper) + Lemma 7 panel ---------------------------------
fig = hb_figure(cfg, 'Fig. 3 Lemma 6', [1000 420]);
ax = subplot(1, 2, 1);  hold(ax, 'on');
tt = linspace(0.05, 2, 400);
ff = 4 * ones(size(tt));  ix = tt > 4/3;
ff(ix) = 4 + (3 * tt(ix) - 4) .^ 2 ./ (4 * (tt(ix) - 1));
patch(ax, [0 9/8 9/8 0], [3.9 3.9 5.1 5.1], [0.80 0.89 0.99], 'EdgeColor', 'none');
h1 = plot(ax, tt, ff, '-', 'Color', S.col(1, :), 'LineWidth', S.lw);
h2 = plot(ax, taus, sup6, 'o', 'Color', S.col(2, :), 'MarkerFaceColor', 'w', 'MarkerSize', 6, 'LineWidth', 1.2);
plot(ax, [4/3 4/3], [3.9 5.1], '--', 'Color', S.ink2, 'LineWidth', 0.9);
text(4/3 + 0.02, 4.85, '\tau = 4/3', 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
text(0.08, 4.55, {'\tau = (9/8)\rho^{\alpha}', 'for \alpha \geq 0'}, 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
axis(ax, [0 2 3.9 5.1]);
hb_axes(ax, '\tau', 'sup_P |\tau c_1 c_3 - c_2^2|', '(a) Lemma 6: the bound 4 holds iff \tau \leq 4/3');
legend([h1 h2], {'piecewise formula', 'numerical supremum'}, 'Location', 'northwest');

ax = subplot(1, 2, 2);  hold(ax, 'on');
bb = linspace(0, 2, 200);
h1 = plot(ax, bb, max(2, 8 * bb - 2), '-', 'Color', S.col(1, :), 'LineWidth', S.lw);
h2 = plot(ax, Bs, sup7, 'o', 'Color', S.col(2, :), 'MarkerFaceColor', 'w', 'MarkerSize', 6, 'LineWidth', 1.2);
plot(ax, [0.5 0.5], [0 14], '--', 'Color', S.ink2, 'LineWidth', 0.9);
text(0.54, 11.5, 'B = 1/2', 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
axis(ax, [0 2 0 14]);
hb_axes(ax, 'B', 'sup_P |c_3 - 2B c_1 c_2|', '(b) Lemma 7: 2 for B \leq 1/2,  8B - 2 for B \geq 1/2');
legend([h1 h2], {'max(2, 8B-2)', 'numerical supremum'}, 'Location', 'southeast');
hb_savefig(fig, cfg, 'fig3_lemma6_lemma7_suprema');
fprintf('   Largest |numerical sup - formula|: Lemma 6: %.2e,  Lemma 7: %.2e\n', ...
        max(abs(sup6 - formula6)), max(abs(sup7 - formula7)));
end

function chk = hb_sec4_bounds(cfg, chk)
%HB_SEC4_BOUNDS  Section 4 / 5.1: sharp bounds of Theorems 1-5 and their dependence
%   on the fractional order alpha.  Table 2, Figures 1 and 2 of the paper, plus
%   Figure A3 (admissible orders for the Hankel bound and the Zalcman switch).
S = hb_style();
fprintf('\n=== 4. Sharp bounds of Theorems 1-5 (Table 2, Figures 1-2) ===\n');

% ---- Table 2 ----------------------------------------------------------
cases = [1 1 0; 2 1 0.5; 2 1 1; 2 1 2; 1 1 0.5; 1 1 1; 1 1 2; 0.5 1.5 0.5; 0.5 1.5 1; 0.5 1.5 2];
paper = [1.0000 0.6667 0.5000 0.6667 0.4444 0.5000 1.4444 0.3333;
         1.2247 0.9428 0.7906 0.9428 0.8889 0.7906 2.3889 0.3651;
         1.5000 1.3333 1.2500 1.3333 1.7778 1.2500 4.0278 0.4000;
         2.2500 2.6667 3.1250 2.6667 7.1111 3.1250 12.1736 0.4800;
         1.4142 1.1547 1.0000 1.1547 1.3333 1.0000 3.3333 0.4082;
         2.0000 2.0000 2.0000 2.0000 4.0000 2.0000 8.0000 0.5000;
         4.0000 6.0000 8.0000 10.0000 36.0000 16.0000 52.0000 0.7500;
         2.0000 1.8856 1.7889 2.1144 3.5556 1.9824 7.5556 0.5270;
         4.0000 5.3333 6.4000 10.6667 28.4444 14.9333 44.4444 0.8333;
         16.0000 42.6667 81.9200 213.3333 1820.4444 600.7467 2076.4444 2.0833];
T = zeros(size(cases, 1), 8);  rows = cell(size(cases, 1), 11);
fprintf('   Table 2 (beta = 0, mu = 1).\n');
fprintf('   (m,j)      alpha    |a2|      |a3|      |a4|   |a3-a2^2|   |H2(2)|  |a2a3-a4|  |T2(2)|   B_alpha\n');
for i = 1:size(cases, 1)
    b = hb_bounds(cases(i, 1), cases(i, 2), cases(i, 3), 0, 1);
    T(i, :) = [b.a2 b.a3 b.a4 b.FS b.H2 b.Z b.T2 b.Balpha];
    fprintf('   (%3.1f,%3.1f) %5.1f %9.4f %9.4f %9.4f %9.4f %10.4f %9.4f %10.4f %8.4f\n', cases(i, :), T(i, :));
    rows(i, :) = [num2cell(cases(i, :)), num2cell(T(i, :))];
end
hb_write_csv(cfg, 'table2_sharp_bounds', 'm,j,alpha,a2,a3,a4,FS_mu1,H2,Zalcman,T2,B_alpha', rows);
chk = hb_check(chk, 'Table 2 (sharp bounds, 10 rows x 8 columns) vs paper', T, paper, 5.1e-5);

% ---- sharpness: the stated extremal functions attain the bounds -------
% p_k(z) = (1+z^k)/(1-z^k): c_n = 2 if k | n, else 0;  p_i(z) = (1+iz)/(1-iz): c_n = 2 i^n.
dev = 0;
cfgs = [1 1 -1 0; 2 1 0.5 0.3; 1 1 2 0; 0.5 1.5 1 0.5; 3 2 -0.7 0.2];
mus  = [1, 0.25, -1, 1 + 1i, 4];
for i = 1:size(cfgs, 1)
    m = cfgs(i, 1); j = cfgs(i, 2); al = cfgs(i, 3); be = cfgs(i, 4); mu = mus(i);
    b = hb_bounds(m, j, al, be, mu);
    [a2, a3, a4] = hb_coeffs(2, 2, 2, m, j, al, be);              % p_1
    [e2, e3, e4] = hb_coeffs(0, 2, 0, m, j, al, be);              % p_2
    [g2, g3, g4] = hb_coeffs(0, 0, 2, m, j, al, be);              % p_3
    [t2, t3] = hb_coeffs(2i, -2, -2i, m, j, al, be);              % p_i
    fs = max(abs(a3 - mu * a2 ^ 2), abs(e3 - mu * e2 ^ 2));
    zc = max(abs(a2 * a3 - a4), abs(g2 * g3 - g4));
    dev = max([dev, abs(a2 - b.a2) / b.a2, abs(e3 - b.a3) / b.a3, abs(g4 - b.a4) / b.a4, ...
               abs(fs - b.FS) / b.FS, abs(abs(e2 * e4 - e3 ^ 2) - b.H2) / b.H2, ...
               abs(zc - b.Z) / b.Z, abs(abs(t2 ^ 2 - t3 ^ 2) - b.T2) / b.T2]);
end
chk = hb_check(chk, 'Sharpness: extremal functions attain all bounds (relative)', dev, 0, 1e-13);

% ---- Figure 1: |H2(2)| bound against alpha ----------------------------
pairs = [1 1; 2 1; 1 2; 0.5 1.5];
al = linspace(-0.75, 3, 300);
fig = hb_figure(cfg, 'Fig. 1 Hankel bound', [640 470]);
ax = axes('Parent', fig);  hold(ax, 'on');
h = zeros(1, 4);  lab = cell(1, 4);
for i = 1:4
    b = hb_bounds(pairs(i, 1), pairs(i, 2), al, 0, 1);
    h(i) = semilogy(ax, al, b.H2, 'LineStyle', S.ls{i}, 'Color', S.col(i, :), 'LineWidth', S.lw);
    lab{i} = sprintf('(m,j) = (%g,%g)', pairs(i, 1), pairs(i, 2));
end
set(ax, 'YScale', 'log');  xlim(ax, [-0.75 3]);
plot(ax, 0, 4/9, 'o', 'Color', S.ink, 'MarkerFaceColor', 'w', 'MarkerSize', 6);
text(0.1, 4/9 * 0.55, '4/9 (bounded turning)', 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
hb_axes(ax, 'fractional order \alpha', 'sharp bound of |H_2(2)|', 'Figure 1.  Theorem 3: |a_2a_4 - a_3^2| \leq 4/(9\Phi_3^{2\alpha}),  \beta = 0');
legend(h, lab, 'Location', 'northwest');
hb_savefig(fig, cfg, 'fig1_hankel_bound_vs_alpha');

% ---- Figure 2: Fekete-Szego bound against real mu ---------------------
alphas = [0 0.5 1 2];
mu = linspace(-1, 2.5, 701);
fig = hb_figure(cfg, 'Fig. 2 Fekete-Szego', [640 470]);
ax = axes('Parent', fig);  hold(ax, 'on');
h = zeros(1, 4);  lab = cell(1, 4);
for k = 1:4
    y = zeros(size(mu));
    for i = 1:numel(mu)
        b = hb_bounds(1, 1, alphas(k), 0, mu(i));  y(i) = b.FS;
    end
    h(k) = plot(ax, mu, y, 'LineStyle', S.ls{k}, 'Color', S.col(k, :), 'LineWidth', S.lw);
    b = hb_bounds(1, 1, alphas(k), 0, 0);
    plot(ax, b.mu0, b.a3, S.mk{k}, 'Color', S.col(k, :), 'MarkerFaceColor', 'w', 'MarkerSize', 7, 'LineWidth', 1.2);
    lab{k} = sprintf('\\alpha = %g,  \\mu_0 = %.3f', alphas(k), b.mu0);
end
axis(ax, [-1 2.5 0 14]);
hb_axes(ax, '\mu (real)', 'sharp bound of |a_3 - \mu a_2^2|', 'Figure 2.  Corollary 1 for (m,j) = (1,1), \beta = 0;  markers: \mu_0');
legend(h, lab, 'Location', 'northeast');
hb_savefig(fig, cfg, 'fig2_fekete_szego_vs_mu');

% ---- Figure A3: admissible orders and the Zalcman switch --------------
fig = hb_figure(cfg, 'A3 thresholds', [1000 420]);
ax = subplot(1, 2, 1);  hold(ax, 'on');
al = linspace(-4, 2, 400);
h = zeros(1, 4);
for i = 1:4
    b = hb_bounds(pairs(i, 1), pairs(i, 2), al, 0, 1);
    h(i) = plot(ax, al, b.tau, 'LineStyle', S.ls{i}, 'Color', S.col(i, :), 'LineWidth', S.lw);
    plot(ax, b.alpha0, 4/3, S.mk{i}, 'Color', S.col(i, :), 'MarkerFaceColor', 'w', 'MarkerSize', 7, 'LineWidth', 1.2);
    lab{i} = sprintf('(%g,%g):  \\alpha_0 = %.4f', pairs(i, 1), pairs(i, 2), b.alpha0);
end
plot(ax, [-4 2], [4/3 4/3], '--', 'Color', S.ink2, 'LineWidth', 0.9);
text(0.3, 4/3 + 0.05, '\tau = 4/3', 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
text(-3.9, 0.82, {'above the dashed line', 'bound (27) fails'}, 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
axis(ax, [-4 2 0.7 2.2]);
hb_axes(ax, 'fractional order \alpha', '\tau = (9/8) \rho^{\alpha}', '(a) Theorem 3 holds iff \tau \leq 4/3, i.e. \alpha \geq \alpha_0(m,j)');
legend(h, lab, 'Location', 'northeast');

ax = subplot(1, 2, 2);  hold(ax, 'on');
al = linspace(-1, 3, 400);
for i = 1:4
    b = hb_bounds(pairs(i, 1), pairs(i, 2), al, 0, 1);
    h(i) = semilogy(ax, al, b.Z, 'LineStyle', S.ls{i}, 'Color', S.col(i, :), 'LineWidth', S.lw);
    b1 = hb_bounds(pairs(i, 1), pairs(i, 2), b.alpha1, 0, 1);
    if b.alpha1 <= 3
        plot(ax, b.alpha1, b1.Z, S.mk{i}, 'Color', S.col(i, :), 'MarkerFaceColor', 'w', 'MarkerSize', 7, 'LineWidth', 1.2);
    end
    lab{i} = sprintf('(%g,%g):  \\alpha_1 = %.4f', pairs(i, 1), pairs(i, 2), b.alpha1);
end
set(ax, 'YScale', 'log');  xlim(ax, [-1 3]);
hb_axes(ax, 'fractional order \alpha', 'sharp bound of |a_2a_3 - a_4|', '(b) Theorem 4: the extremal function switches at \alpha_1 (markers)');
legend(h, lab, 'Location', 'northwest');
hb_savefig(fig, cfg, 'figA3_thresholds_alpha0_alpha1');
fprintf(['   Reading the figures: log of every bound is (piecewise) affine in alpha; larger j / smaller m\n' ...
         '   means stronger smoothing by T_{m,j} and therefore faster growth of the bounds with alpha.\n']);
end

function chk = hb_sec5_montecarlo(cfg, chk)
%HB_SEC5_MONTECARLO  Section 5.2: Monte Carlo verification of Theorems 1-5.
%   N random Caratheodory functions (Herglotz measures with 1-5 atoms) are
%   mapped to the class through (18) for the eight configurations of Table 3;
%   each functional is divided by its sharp bound.  No ratio may exceed 1.
%   Table 3 and Figure 4 of the paper, plus the negative control alpha < alpha0.
S = hb_style();
N = cfg.N;
fprintf('\n=== 5. Monte Carlo verification (Table 3, Figure 4), N = %d ===\n', N);
fprintf(['   Herglotz: p(z) = int (1+e^{it}z)/(1-e^{it}z) dnu(t), so c_k = 2 int e^{ikt} dnu(t).\n' ...
         '   Random discrete measures nu give random members of the class; ratio = functional / bound.\n\n']);
hb_seed(cfg.seed);
[c1, c2, c3] = hb_random_caratheodory(N);

%          m    j    alpha  beta   mu
C = { 1,   1,   -1,    0,    1;
      2,   1,   -0.75, 0.3,  0.25;
      1,   1,    0,    0,    1;
      1,   1,    1,    0,    0.5;
      0.5, 1.5,  2,    0.5, -1;
      2,   1,    1.5,  0.25, 2;
      0.5, 1.5,  1,    0,    1 + 1i;
      3,   2,    0.5,  0,    4 };
nC = size(C, 1);  nb = 60;
counts = zeros(nb, 4);  maxr = zeros(nC, 7);  Bal = zeros(nC, 1);
rows = cell(nC, 13);
fprintf('     m    j   alpha  beta    mu      B_alpha   |a2|    |a3|    |a4|     FS    |H2(2)|    Z     |T2(2)|\n');
for k = 1:nC
    m = C{k, 1}; j = C{k, 2}; al = C{k, 3}; be = C{k, 4}; mu = C{k, 5};
    b = hb_bounds(m, j, al, be, mu);
    [a2, a3, a4] = hb_coeffs(c1, c2, c3, m, j, al, be);
    r = [abs(a2) / b.a2, abs(a3) / b.a3, abs(a4) / b.a4, abs(a3 - mu * a2 .^ 2) / b.FS, ...
         abs(a2 .* a4 - a3 .^ 2) / b.H2, abs(a2 .* a3 - a4) / b.Z, abs(a2 .^ 2 - a3 .^ 2) / b.T2];
    maxr(k, :) = max(r, [], 1);  Bal(k) = b.Balpha;
    for q = 1:4
        idx = min(floor(r(:, q + 3) * nb) + 1, nb);
        counts(:, q) = counts(:, q) + accumarray(idx, 1, [nb 1]);
    end
    if imag(mu) ~= 0, mus = sprintf('%g%+gi', real(mu), imag(mu)); else, mus = sprintf('%g', mu); end
    fprintf('   %4.1f %4.1f %6.2f %5.2f %7s %9.4f %7.4f %7.4f %7.4f %7.4f %7.4f %7.4f %7.4f\n', ...
            m, j, al, be, mus, b.Balpha, maxr(k, :));
    rows(k, :) = [{m, j, al, be, mus, b.Balpha}, num2cell(maxr(k, :))];
end
hb_write_csv(cfg, 'table3_montecarlo_max_ratios', ...
    'm,j,alpha,beta,mu,B_alpha,max_a2,max_a3,max_a4,max_FS,max_H2,max_Zalcman,max_T2', rows);
chk = hb_check(chk, 'Table 3: B_alpha column vs paper', Bal, ...
               [0.2222; 0.2035; 0.3333; 0.5000; 1.0417; 0.3286; 0.8333; 0.3637], 5.1e-5);
chk = hb_check(chk, 'Monte Carlo: no ratio exceeds 1 (largest excess over 1)', max(0, max(maxr(:)) - 1), 0, 1e-12);
if N >= 2e5
    chk = hb_check(chk, 'Monte Carlo: every bound approached within 5e-3 (Table 3 columns)', ...
                   max(0, 1 - min(min(maxr(:, 1:6)))), 0, 5e-3);
end
fprintf('   Largest ratio overall: 1 %+.2e;  smallest column maximum: %.4f\n', max(maxr(:)) - 1, min(maxr(:)));

% ---- negative control: alpha < alpha0 ---------------------------------
m = 1; j = 1; al = -2;
b  = hb_bounds(m, j, al, 0, 1);
th = acos(sqrt((3 * b.tau - 4) / (8 * (b.tau - 1))));
cc = 2 * cos((1:3) * th);
[a2, a3, a4] = hb_coeffs(cc(1), cc(2), cc(3), m, j, al, 0);
ratioNeg = abs(a2 * a4 - a3 ^ 2) / b.H2;
fprintf('   Negative control (m,j) = (1,1), alpha = -2 < alpha0 = %.4f:  |H2(2)| / bound(27) = %.4f  (> 1)\n', b.alpha0, ratioNeg);
chk = hb_check(chk, 'Negative control: ratio 1.0109 for alpha = -2 < alpha0', ratioNeg, 1.0109, 5.1e-5);
fracViol = mean(abs(hb_h2(c1, c2, c3, m, j, al)) / b.H2 > 1);
fprintf('   Share of the random sample violating (27) at alpha = -2: %.3g %%\n', 100 * fracViol);

% ---- Figure 4 ---------------------------------------------------------
ttl = {'(a) |a_3 - \mu a_2^2| / sharp bound', '(b) |H_2(2)| / sharp bound', ...
       '(c) |a_2a_3 - a_4| / sharp bound', '(d) |T_2(2)| / sharp bound'};
fig = hb_figure(cfg, 'Fig. 4 Monte Carlo', [1000 700]);
edges = (0:nb) / nb;
for q = 1:4
    ax = subplot(2, 2, q);  hold(ax, 'on');
    y = counts(:, q);  y(y == 0) = NaN;
    lo = 10 ^ floor(log10(min(y)));  hi = 10 ^ ceil(log10(max(y)));
    for i = 1:nb
        if ~isnan(y(i))
            patch(ax, [edges(i) edges(i + 1) edges(i + 1) edges(i)] + [1 -1 -1 1] * 0.0012, ...
                  [lo lo y(i) y(i)], S.col(1, :), 'EdgeColor', 'none');
        end
    end
    plot(ax, [1 1], [lo hi], '--', 'Color', S.ink, 'LineWidth', 1.1);
    set(ax, 'YScale', 'log');  axis(ax, [-0.03 1.06 lo hi]);
    hb_axes(ax, 'ratio', 'count', ttl{q});
end
hb_savefig(fig, cfg, 'fig4_montecarlo_ratio_histograms');
fprintf(['   Reading the figure: all mass lies left of the dashed line (ratio = 1) and reaches it,\n' ...
         '   i.e. the bounds are never exceeded and are sharp.\n']);
end

function h = hb_h2(c1, c2, c3, m, j, al)
[a2, a3, a4] = hb_coeffs(c1, c2, c3, m, j, al, 0);
h = a2 .* a4 - a3 .^ 2;
end

function chk = hb_sec6_applications(cfg, chk)
%HB_SEC6_APPLICATIONS  Section 6: applications.
%   6.1  A priori truncation bound E_N(r) (Corollary 3, Table 4) and the exact
%        tail (33) of the Grunwald-Letnikov weights.
%   6.2  Admissibility test tau_L <= 4/3 for other multiplier operators
%        (Proposition 3, Table 5): Salagean, Al-Oboudi, Owa-Srivastava.
S = hb_style();
fprintf('\n=== 6. Applications: truncation bounds and the admissibility test ===\n');

% ---- Table 4 ----------------------------------------------------------
cases = [1 1 0; 1 1 -1; 1 1 1; 1 1 2; 2 1 -1; 2 1 1; 2 1 2; 0.5 1.5 -1; 0.5 1.5 1; 0.5 1.5 2];
paper = [17 113 1189; 14 75 602; 21 159 1901; 26 210 2691; 14 80 656; 20 153 1832; 24 197 2548; ...
         11 55 344; 25 190 2346; 33 277 3653];
rs = [0.5 0.9 0.99];
T = zeros(size(cases, 1), 3);  rows = cell(size(cases, 1), 6);
fprintf('   Table 4.  Smallest N with E_N(r) <= 1e-6 (gamma = 0, beta = 0): a guaranteed stopping rule.\n');
fprintf('   (m,j)      alpha   r=0.5   r=0.9   r=0.99\n');
for i = 1:size(cases, 1)
    for k = 1:3
        [E, T(i, k)] = hb_tail(cases(i, 1), cases(i, 2), cases(i, 3), 0, 0, rs(k), 1e-6); %#ok<ASGLU>
    end
    fprintf('   (%3.1f,%3.1f) %5.0f %7d %7d %7d\n', cases(i, :), T(i, :));
    rows(i, :) = [num2cell(cases(i, :)), num2cell(T(i, :))];
end
hb_write_csv(cfg, 'table4_truncation_N', 'm,j,alpha,N_r0.5,N_r0.9,N_r0.99', rows);
chk = hb_check(chk, 'Table 4 (stopping index N, 10 rows x 3 radii) vs paper', T, paper, 0);

% sharpness of (31): for f_* all terms are positive at z = r, so the actual
% truncation error equals E_N(r).  Evaluated independently for (m,j)=(1,1),
% alpha = 1, gamma = 0, where f_*(z) = z + 2 z^2/(1-z) in closed form.
r = 0.9;  Ns = [5 20 80];
E = hb_tail(1, 1, 1, 0, 0, r, 1e-6);
act = zeros(size(Ns));
for k = 1:numel(Ns)
    act(k) = (r + 2 * r ^ 2 / (1 - r)) - (r + 2 * sum(r .^ (2:Ns(k))));
end
chk = hb_check(chk, 'Corollary 3 is attained by f_* (closed form, r = 0.9)', E(Ns)', act, 1e-12);

% ---- Grunwald-Letnikov tail (33) --------------------------------------
al = 0.8;  L = (1:5000)';
w  = zeros(6000001, 1);  w(1) = 1;                 % c_j, j = 0..6e6 (recursion)
jj = (1:6000000)';
w(2:end) = cumprod(1 - (al + 1) ./ jj);
direct = flipud(cumsum(flipud(abs(w(2:end)))));    % sum_{j >= k} |c_j|
tailF  = exp(gammaln(L + 1 - al) - gammaln(1 - al) - gammaln(L + 1));
% the recursion sum is itself cut at 6e6, so add the exact remainder there
rem6   = exp(gammaln(6000001 - al) - gammaln(1 - al) - gammaln(6000001));
errGL  = max(abs(direct(L + 1) + rem6 - tailF));
chk = hb_check(chk, 'GL tail (33): closed form = direct summation, L = 1..5000', errGL, 0, 1e-9);
L2 = find(tailF < 1e-2, 1, 'first');  L3 = find(tailF < 1e-3, 1, 'first');
fprintf('   Grunwald-Letnikov, alpha = 0.8: tail < 1e-2 for L >= %d,  < 1e-3 for L >= %d\n', L2, L3);
chk = hb_check(chk, 'GL short-memory lengths L = 47 and L = 837 vs paper', [L2 L3], [47 837], 0);
clear w direct jj

% ---- Table 5 ----------------------------------------------------------
kS  = log(32/27) / log(9/8) ;                       % Salagean: (9/8)^(k+1) <= 4/3
kAO = @(d) log(32/27) ./ log((1 + 2 * d) .^ 2 ./ ((1 + d) .* (1 + 3 * d)));
lamOS = 60/47;
dAO1  = (5 + 2 * sqrt(10)) / 6;
vals  = [kS, kAO(0.5), kAO(1), kAO(2), lamOS];
fprintf('   Table 5.  Classical Hankel bound |H2(2)| <= 4(1-beta)^2/(9 lambda_3^2) holds iff tau_L <= 4/3:\n');
fprintf('     Salagean D^k                         k      <= %.4f\n', vals(1));
fprintf('     Al-Oboudi D^k_delta, delta = 0.5     k      <= %.4f\n', vals(2));
fprintf('     Al-Oboudi D^k_delta, delta = 1       k      <= %.4f\n', vals(3));
fprintf('     Al-Oboudi D^k_delta, delta = 2       k      <= %.4f\n', vals(4));
fprintf('     Al-Oboudi, k = 1                     delta  <= %.4f\n', dAO1);
fprintf('     Owa-Srivastava Omega^lambda          lambda <= %.4f = 60/47\n', vals(5));
rows = {'Salagean D^k', 'k', vals(1); 'Al-Oboudi delta=0.5', 'k', vals(2); 'Al-Oboudi delta=1', 'k', vals(3); ...
        'Al-Oboudi delta=2', 'k', vals(4); 'Al-Oboudi k=1', 'delta', dAO1; 'Owa-Srivastava', 'lambda', vals(5)};
hb_write_csv(cfg, 'table5_admissibility_thresholds', 'operator,parameter,largest_admissible_value', rows);
chk = hb_check(chk, 'Table 5 thresholds vs paper', [vals(1:4) dAO1 vals(5)], [1.4425 2.6325 1.4425 0.9745 1.8874 1.2766], 5.1e-5);
% tau_L evaluated from the multipliers themselves (independent of (34), (35))
tauL = @(l2, l3, l4) 9 * l3 .^ 2 ./ (8 * l2 .* l4);
lamOSn = @(n, la) exp(gammaln(n + 1) + gammaln(2 - la) - gammaln(n + 1 - la));
tOS = tauL(lamOSn(2, lamOS), lamOSn(3, lamOS), lamOSn(4, lamOS));
tAO = tauL(1 + dAO1, 1 + 2 * dAO1, 1 + 3 * dAO1);
tSa = tauL(2 ^ kS, 3 ^ kS, 4 ^ kS);
chk = hb_check(chk, 'tau_L = 4/3 exactly at the three thresholds (from multipliers)', [tOS tAO tSa], [4/3 4/3 4/3], 1e-12);

% ---- Figure A4: truncation --------------------------------------------
fig = hb_figure(cfg, 'A4 truncation', [1000 420]);
ax = subplot(1, 2, 1);  hold(ax, 'on');
sel = [1 1 -1; 1 1 0; 1 1 1; 1 1 2; 0.5 1.5 2];
h = zeros(1, size(sel, 1));  lab = cell(1, size(sel, 1));
for i = 1:size(sel, 1)
    [E, Nmin] = hb_tail(sel(i, 1), sel(i, 2), sel(i, 3), 0, 0, 0.9, 1e-6);
    Nn = 1:400;
    h(i) = semilogy(ax, Nn, E(Nn), 'LineStyle', S.ls{i}, 'Color', S.col(i, :), 'LineWidth', S.lw);
    plot(ax, Nmin, E(Nmin), S.mk{i}, 'Color', S.col(i, :), 'MarkerFaceColor', 'w', 'MarkerSize', 7, 'LineWidth', 1.2);
    lab{i} = sprintf('(%g,%g), \\alpha = %g:  N = %d', sel(i, :), Nmin);
end
plot(ax, [1 400], [1e-6 1e-6], '--', 'Color', S.ink2, 'LineWidth', 0.9);
set(ax, 'YScale', 'log');  axis(ax, [0 400 1e-12 1e6]);
hb_axes(ax, 'number of terms N', 'E_N(0.9)', '(a) Corollary 3: guaranteed truncation error at r = 0.9 (\gamma = 0)');
legend(h, lab, 'Location', 'northeast');

ax = subplot(1, 2, 2);  hold(ax, 'on');
Lp = unique(round(logspace(0, log10(5000), 80)))';
als = [0.3 0.5 0.8];  h = zeros(1, 3);  lab = cell(1, 3);
for k = 1:3
    tf = exp(gammaln(Lp + 1 - als(k)) - gammaln(1 - als(k)) - gammaln(Lp + 1));
    h(k) = loglog(ax, Lp, tf, 'LineStyle', S.ls{k}, 'Color', S.col(k, :), 'LineWidth', S.lw);
    lab{k} = sprintf('\\alpha = %g', als(k));
end
plot(ax, [L2 L3], tailF([L2 L3]), 'o', 'Color', S.col(3, :), 'MarkerFaceColor', 'w', 'MarkerSize', 7, 'LineWidth', 1.2);
text(L2 * 1.25, tailF(L2) * 1.5, sprintf('L = %d', L2), 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
text(L3 * 0.2, tailF(L3) * 0.6, sprintf('L = %d', L3), 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
set(ax, 'XScale', 'log', 'YScale', 'log');
hb_axes(ax, 'memory length L', 'tail \Sigma_{j>L} |c_j^{(\alpha)}|', '(b) Eq. (33): exact tail of the Grunwald-Letnikov weights');
legend(h, lab, 'Location', 'southwest');
hb_savefig(fig, cfg, 'figA4_truncation_bounds');

% ---- Figure A5: admissibility test ------------------------------------
fig = hb_figure(cfg, 'A5 admissibility', [1000 420]);
ax = subplot(1, 2, 1);  hold(ax, 'on');
k = linspace(0, 3, 300);
ds = [1 0.5 2];  h = zeros(1, 3);  lab = cell(1, 3);
nm = {'Salagean D^k (= Al-Oboudi, \delta = 1)', 'Al-Oboudi, \delta = 0.5', 'Al-Oboudi, \delta = 2'};
for i = 1:3                     % lambda_n = (1 + (n-1) delta)^k;  delta = 1 is Salagean
    d = ds(i);
    h(i) = plot(ax, k, 9/8 * ((1 + 2 * d) ^ 2 / ((1 + d) * (1 + 3 * d))) .^ k, ...
                'LineStyle', S.ls{i}, 'Color', S.col(i, :), 'LineWidth', S.lw);
    plot(ax, kAO(d), 4/3, S.mk{i}, 'Color', S.col(i, :), 'MarkerFaceColor', 'w', 'MarkerSize', 7, 'LineWidth', 1.2);
    lab{i} = sprintf('%s:  k \\leq %.4f', nm{i}, kAO(d));
end
plot(ax, [0 3], [4/3 4/3], '--', 'Color', S.ink2, 'LineWidth', 0.9);
text(0.05, 4/3 + 0.03, '\tau_L = 4/3', 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
axis(ax, [0 3 1.05 2.15]);
hb_axes(ax, 'order k', '\tau_L = 9\lambda_3^2 / (8\lambda_2\lambda_4)', '(a) Differential operators: admissible below the dashed line');
legend(h, lab, 'Location', 'northwest');

ax = subplot(1, 2, 2);  hold(ax, 'on');
la = linspace(0, 1.9, 300);
h1 = plot(ax, la, 27/32 * (4 - la) ./ (3 - la), '-', 'Color', S.col(1, :), 'LineWidth', S.lw);
plot(ax, [0 1.9], [4/3 4/3], '--', 'Color', S.ink2, 'LineWidth', 0.9);
plot(ax, lamOS, 4/3, 'o', 'Color', S.col(1, :), 'MarkerFaceColor', 'w', 'MarkerSize', 7, 'LineWidth', 1.2);
text(lamOS - 0.62, 4/3 + 0.05, '\lambda = 60/47 \approx 1.2766', 'Parent', ax, 'Color', S.ink, 'FontSize', S.fs);
axis(ax, [0 1.9 1.05 1.9]);
hb_axes(ax, 'fractional order \lambda', '\tau_L', '(b) Owa-Srivastava operator \Omega^{\lambda}:  \tau_L = (27/32)(4-\lambda)/(3-\lambda)');
hb_savefig(fig, cfg, 'figA5_admissibility_test');
fprintf(['   Reading the figures: integral-type operators (alpha >= 0) always stay below tau = 4/3;\n' ...
         '   differential operators of moderate order cross it, so the classical Hankel bound must be re-checked.\n']);
end

function hb_seed(seed)
%HB_SEED  Reproducible seeding in MATLAB and GNU Octave.
if exist('rng') > 0 %#ok<EXIST>
    rng(seed, 'twister');
else
    rand('twister', seed);  randn('twister', seed); %#ok<RAND>
end
end

function cmap = hb_seqmap()
%HB_SEQMAP  Sequential single-hue (blue) colormap, light -> dark.
anchors = [204 227 253; 132 185 243; 51 140 237; 27 100 190; 14 61 126] / 255;
x  = linspace(0, 1, size(anchors, 1));
xi = linspace(0, 1, 128)';
cmap = [interp1(x, anchors(:, 1), xi), interp1(x, anchors(:, 2), xi), interp1(x, anchors(:, 3), xi)];
end

function S = hb_style()
%HB_STYLE  Shared plotting style: fixed categorical colour order + line styles.
%   Colours are assigned to entities in this fixed order and never cycled;
%   line style and marker repeat the identity, so no series is colour-only.
S.col = [ 37 125 224;    % 1 blue
         244 114  48;    % 2 orange
           0 184 148;    % 3 aqua
         242 166   0;    % 4 yellow
         238 127 172;    % 5 magenta
           0 138  23;    % 6 green
         106  76 226;    % 7 violet
         236  70  71] / 255;   % 8 red
S.ls   = {'-', '--', '-.', ':', '-', '--', '-.', ':'};
S.mk   = {'o', 's', '^', 'd', 'v', '>', 'p', 'h'};
S.ink  = [0.10 0.10 0.10];
S.ink2 = [0.40 0.40 0.40];
S.grid = [0.85 0.85 0.85];
S.lw   = 1.6;
S.fs   = 10;
end

function [best, qbest] = hb_sup_functional(kind, par, nStarts)
%HB_SUP_FUNCTIONAL  Numerical supremum over the Caratheodory class P.
%   kind = 'lemma6':  sup |par*c1*c3 - c2^2|      (par = tau)
%   kind = 'lemma7':  sup |c3 - 2*par*c1*c2|      (par = B)
%   The full parametrization of Lemma 2 is used (c in [0,2], x in the closed
%   disk, |zeta| = 1) through the unconstrained variables q in R^4:
%       c = 2*sin(q1)^2, |x| = sin(q2)^2, arg x = q3, arg zeta = q4.
%   Nelder-Mead (fminsearch) is started from nStarts random points and the
%   best point is polished by two restarts.
opts = optimset('Display', 'off', 'TolX', 1e-13, 'TolFun', 1e-15, ...
                'MaxIter', 6000, 'MaxFunEvals', 12000);
obj  = @(q) -hb_value(kind, par, q);
best = -Inf;  qbest = zeros(1, 4);
for s = 1:nStarts
    q0 = [pi * rand, pi * rand, 2 * pi * rand, 2 * pi * rand];
    [q, fv] = fminsearch(obj, q0, opts);
    if -fv > best, best = -fv; qbest = q; end
end
for s = 1:2
    [q, fv] = fminsearch(obj, qbest, opts);
    if -fv > best, best = -fv; qbest = q; end
end
end

function v = hb_value(kind, par, q)
c    = 2 * sin(q(1)) ^ 2;
x    = sin(q(2)) ^ 2 * exp(1i * q(3));
zeta = exp(1i * q(4));
[c1, c2, c3] = hb_c_from_param(c, x, zeta);
if strcmp(kind, 'lemma6')
    v = abs(par * c1 * c3 - c2 ^ 2);
else
    v = abs(c3 - 2 * par * c1 * c2);
end
end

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

function hb_write_csv(cfg, name, header, rows)
%HB_WRITE_CSV  Write a cell array of rows (strings/numbers) to results/tables.
file = fullfile(cfg.outdir, 'tables', [name '.csv']);
fid  = fopen(file, 'w');
fprintf(fid, '%s\n', header);
for i = 1:size(rows, 1)
    parts = cell(1, size(rows, 2));
    for k = 1:size(rows, 2)
        v = rows{i, k};
        if ischar(v)
            parts{k} = v;
        elseif abs(v - round(v)) < 1e-12 && abs(v) < 1e9
            parts{k} = sprintf('%d', round(v));
        else
            parts{k} = sprintf('%.6g', v);
        end
    end
    line = parts{1};
    for k = 2:numel(parts), line = [line ',' parts{k}]; end %#ok<AGROW>
    fprintf(fid, '%s\n', line);
end
fclose(fid);
fprintf('   [table saved]  results/tables/%s.csv\n', name);
end
