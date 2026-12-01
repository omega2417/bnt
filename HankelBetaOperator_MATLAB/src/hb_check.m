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
