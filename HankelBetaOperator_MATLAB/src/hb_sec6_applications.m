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
