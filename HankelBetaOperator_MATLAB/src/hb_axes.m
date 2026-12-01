function hb_axes(ax, xl, yl, ttl)
%HB_AXES  Apply the shared axes style (recessive grid, labels, title).
S = hb_style();
set(ax, 'FontSize', S.fs, 'Box', 'on', 'XColor', S.ink2, 'YColor', S.ink2, ...
        'GridColor', S.grid, 'GridAlpha', 1, 'Layer', 'bottom');
grid(ax, 'on');
xlabel(ax, xl, 'Color', S.ink);
ylabel(ax, yl, 'Color', S.ink);
if nargin > 3 && ~isempty(ttl)
    title(ax, ttl, 'Color', S.ink, 'FontWeight', 'normal', 'FontSize', S.fs + 1);
end
end
