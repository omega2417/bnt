function cmap = hb_seqmap()
%HB_SEQMAP  Sequential single-hue (blue) colormap, light -> dark.
anchors = [204 227 253; 132 185 243; 51 140 237; 27 100 190; 14 61 126] / 255;
x  = linspace(0, 1, size(anchors, 1));
xi = linspace(0, 1, 128)';
cmap = [interp1(x, anchors(:, 1), xi), interp1(x, anchors(:, 2), xi), interp1(x, anchors(:, 3), xi)];
end
