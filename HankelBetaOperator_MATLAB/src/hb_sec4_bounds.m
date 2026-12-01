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
