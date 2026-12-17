FROM scratch AS final

# copy over modules
COPY src /system_files/usr/lib/synergy/synergy

# copy over launcher
COPY scripts/synergy /system_files/usr/bin/
