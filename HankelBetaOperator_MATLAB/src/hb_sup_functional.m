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
