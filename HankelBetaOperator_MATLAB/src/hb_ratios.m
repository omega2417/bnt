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
