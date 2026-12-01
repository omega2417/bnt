function fig = hb_figure(cfg, name, wh)
%HB_FIGURE  Create a white figure of size wh = [width height] in pixels.
vis = 'on';
if ~cfg.showFigures, vis = 'off'; end
fig = figure('Name', name, 'Color', 'w', 'Visible', vis, ...
             'Position', [60 60 wh(1) wh(2)], ...
             'PaperPositionMode', 'auto');
end
