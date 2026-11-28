% Mixed layer depth for the Argo gridded product. Run from the repository root.
file = 'data/argo_grid_2023.nc';
sigma0 = ncread(file, 'sigma0');   % (lon, lat, depth)
z = double(ncread(file, 'depth')); % 0.5:1:199.5 m, positive down
mld = compute_mld(sigma0, z);
fprintf('MLD: min %.1f m, mean %.1f m, max %.1f m, NaN %d\n', ...
    min(mld(:)), mean(mld(:), 'omitnan'), max(mld(:)), nnz(isnan(mld)));
