function hb_seed(seed)
%HB_SEED  Reproducible seeding in MATLAB and GNU Octave.
if exist('rng') > 0 %#ok<EXIST>
    rng(seed, 'twister');
else
    rand('twister', seed);  randn('twister', seed); %#ok<RAND>
end
end
