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
