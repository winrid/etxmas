#!/bin/sh
# usage: upload.sh <file>...   copies each file into /opt/etlegacy/legacy on the ET server
# (as .part, then renamed, so the server never sees half a pk3); skips files already there
# with the same contents. Key: $ET_KEY (default E:/et_winricklabs_etadmin_ed25519).
# winricklabs.cfg lives in /opt/etlegacy/etmain (only the file is writable there):
#   ssh ... "cat > /opt/etlegacy/etmain/winricklabs.cfg" < winricklabs.cfg
# then: sudo systemctl restart etlegacy
K="${ET_KEY:-/e/et_winricklabs_etadmin_ed25519}"
H=etadmin@et.winricklabs.com
D=/opt/etlegacy/legacy
SSH="ssh -i $K -o IdentitiesOnly=yes -o BatchMode=yes"
for f in "$@"; do
    b=$(basename "$f")
    local_size=$(stat -c %s "$f")
    local_md5=$(md5sum "$f" | cut -d' ' -f1)
    remote_md5=$($SSH $H "md5sum '$D/$b' 2>/dev/null" | cut -d' ' -f1)
    if [ "$local_md5" = "$remote_md5" ]; then
        echo "skip $b"
        continue
    fi
    scp -q -i "$K" -o IdentitiesOnly=yes -o BatchMode=yes "$f" "$H:$D/$b.part" &&
        $SSH $H "chmod 644 '$D/$b.part' && mv -f '$D/$b.part' '$D/$b'" &&
        echo "ok $b $local_size" || { echo "FAIL $b"; exit 1; }
done
