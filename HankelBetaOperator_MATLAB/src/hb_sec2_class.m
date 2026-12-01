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
