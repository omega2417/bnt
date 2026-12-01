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
