function S = hb_style()
%HB_STYLE  Shared plotting style: fixed categorical colour order + line styles.
%   Colours are assigned to entities in this fixed order and never cycled;
%   line style and marker repeat the identity, so no series is colour-only.
S.col = [ 37 125 224;    % 1 blue
         244 114  48;    % 2 orange
           0 184 148;    % 3 aqua
         242 166   0;    % 4 yellow
         238 127 172;    % 5 magenta
           0 138  23;    % 6 green
         106  76 226;    % 7 violet
         236  70  71] / 255;   % 8 red
S.ls   = {'-', '--', '-.', ':', '-', '--', '-.', ':'};
S.mk   = {'o', 's', '^', 'd', 'v', '>', 'p', 'h'};
S.ink  = [0.10 0.10 0.10];
S.ink2 = [0.40 0.40 0.40];
S.grid = [0.85 0.85 0.85];
S.lw   = 1.6;
S.fs   = 10;
end
