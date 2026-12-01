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
