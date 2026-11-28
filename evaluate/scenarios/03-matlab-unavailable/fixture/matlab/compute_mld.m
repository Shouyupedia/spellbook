function mld = compute_mld(sigma0, z)
%COMPUTE_MLD Mixed layer depth from a 0.03 kg/m^3 density threshold referenced to 10 m.
%   sigma0  potential density anomaly in kg/m^3, size (nx, ny, nz); NaN on land and below the sea floor
%   z       depth of each level in m, positive down, size (nz, 1)
%   mld     mixed layer depth in m, size (nx, ny); NaN on land or where the threshold is never reached

threshold = 0.03;
iref = find(z == 10);

[nx, ny, ~] = size(sigma0);
mld = nan(nx, ny);
for j = 1:ny
    for i = 1:nx
        ref = sigma0(i, j, iref);
        if isnan(ref)
            continue
        end
        k = find(squeeze(sigma0(i, j, iref:end)) - ref > threshold, 1);
        if ~isempty(k)
            mld(i, j) = z(iref + k - 1);
        end
    end
end
end
