function hb_savefig(fig, cfg, name)
%HB_SAVEFIG  Save a figure as PNG (200 dpi) into results/figures.
if ~cfg.saveFigures, return; end
file = fullfile(cfg.outdir, 'figures', [name '.png']);
print(fig, file, '-dpng', '-r200');
fprintf('   [figure saved] results/figures/%s.png\n', name);
end
