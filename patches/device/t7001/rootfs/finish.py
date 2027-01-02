"""收尾：本机个性化的 15.8.8 SEP 固件、Preboot 固件与票据、Data 初始化、出厂数据（在原机 Hardware 卷，按角色找）。"""
from core.apfs import Apfs
from patches.shared.rootfs import finish

HW_MNT, HARDWARE_ROLE = "/mnt9", 0x140


class Finish(finish.Finish):
    id = "rootfs.finish"
    versions = ("ios16", "ios17")
    note = "SEP 固件、Preboot、Data 与出厂数据"

    def apply(self, ctx, art=None):
        session = ctx.ssh

        def factory(dest):
            hardware = Apfs(ctx).slice_by_role(HARDWARE_ROLE)
            if hardware is None:
                raise RuntimeError("容器里找不到 role=Hardware 的卷")
            session.sh(f"mkdir -p {HW_MNT}")
            session.mount(hardware, HW_MNT, ro=True)
            source = f"{HW_MNT}/FactoryData/System/Library/Caches/com.apple.factorydata"
            # 重跑时上次拷的还在，-p 带过去的保护使它们覆盖不了；内容是本机出厂数据，不会变，已有的跳过
            session.sh(f'ls -A {source} | while IFS= read -r name; do '
                       f'[ -e {dest}/"$name" ] || cp -Rp {source}/"$name" {dest}/ || exit 1; done')
            session.umount(HW_MNT)
        finish.finish(ctx, sep=session.build_sep_firmware(), factory=factory)
