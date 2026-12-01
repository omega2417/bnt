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
