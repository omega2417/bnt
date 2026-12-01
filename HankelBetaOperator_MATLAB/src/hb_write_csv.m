function hb_write_csv(cfg, name, header, rows)
%HB_WRITE_CSV  Write a cell array of rows (strings/numbers) to results/tables.
file = fullfile(cfg.outdir, 'tables', [name '.csv']);
fid  = fopen(file, 'w');
fprintf(fid, '%s\n', header);
for i = 1:size(rows, 1)
    parts = cell(1, size(rows, 2));
    for k = 1:size(rows, 2)
        v = rows{i, k};
        if ischar(v)
            parts{k} = v;
        elseif abs(v - round(v)) < 1e-12 && abs(v) < 1e9
            parts{k} = sprintf('%d', round(v));
        else
            parts{k} = sprintf('%.6g', v);
        end
    end
    line = parts{1};
    for k = 2:numel(parts), line = [line ',' parts{k}]; end %#ok<AGROW>
    fprintf(fid, '%s\n', line);
end
fclose(fid);
fprintf('   [table saved]  results/tables/%s.csv\n', name);
end
