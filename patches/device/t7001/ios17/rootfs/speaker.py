"""17.7.12 的 VirtualAudio 不认 J81，音频流起不来、音量调不了。

它仍认得 J81 的产品号（49，名字 j81），但通路设置、处理链、麦克风、TTY 四张表里没有 J81，落到默认分支；16.7.16 里有。
做法同 mini 2（device/s5l8960x/rootfs/speaker.py）：四张表接到 J71b（iPad 6，17 用户态那台，编号 45）上，名字用 j81（读本机的声音文件），
J71b 的设置里和 16.7.16 的 J81 不同的项改成 J81 的：扬声器保护 mstk → mdp2，麦克风顶部 → 侧面。
J81 在 16 里没有的可选项保留 J71b 的值：清掉有效位时插件初始化抛 bad_optional_access，整机没声（上机见到的）。
处理链和麦克风表照用 J71b 的，没有逐项对照。J71b 专用的字符串在 J81 上用不到，新名字写在原处（听力辅助那个放不下，占一条日志格式串）。
"""
from pathlib import Path

from patches.device.s5l8960x.rootfs import speaker
from patches.lib.userland import macho_patch

J71B, J81 = 45, 49


def _string(offset, before, after):
    """原地改 C 字符串；新的比原来长时，before 要把后面被占掉的字符串一起写上。"""
    return offset, before[:len(after) + 1], after + b"\0"


EDITS = (
    # 表：TTY（一格 1 字节）、处理链、麦克风、通路设置（一格 2 字节，J81 那格原来是默认分支）
    (0x42a07e + J81, b"\x01", b"\x00"),
    *((offset, before.to_bytes(2, "little"), after.to_bytes(2, "little")) for offset, before, after in (
        (0x42a164 + 2 * (J81 - 9), 594, 824),
        (0x42a266 + 2 * J81, 158, 66),
        (0x42a3f8 + 2 * (J81 - 9), 2908, 2479))),
    # J71b 的通路设置。可选项是 {值 4 字节, 有效位}
    (0x3f2c48, 0x528e062a, 0x528c862a),   # 'top1' → 'sid1'
    (0x3f2c4c, 0x72ae8dea, 0x72ae6d2a),
    (0x3f2cb8, 0xb9004be8, 0xb9004bff),   # J71b 独有的开关
    (0x3f2cc0, 0x79009fe9, 0x79009fff),
    (0x3f2cd4, 0xb9013bff, 0xd503201f),   # 保留默认的 2.0
    (0x3f2d04, 0x3200c3e9, 0x320083e9),   # 开关 0x01010101 → 0x00010001
    (0x3f2d0c, 0x52b84009, 0x52b80809),   # -32.0 → -3.0
    (0x3f2d1c, 0x528e8d6a, 0x528e064a),   # 'mstk' → 'mdp2'
    (0x3f2d20, 0x72adae6a, 0x72adac8a),
    (0x3f2d78, 0xb902dbe8, 0xb902dbff),   # 11 → 0
    (0x3f2d84, 0x528003a9, 0x528002c9),   # 29 → 22
    # 这一段整段重写：{值, 有效位 = w8 = 1} 成对存，12、6、2、24、1 照 J71b，28、9、17、20 是 J81 的
    (0x3f2d9c, 0x52800189, 0x910c03ec),   # add x12, sp, #0x300
    (0x3f2da0, 0xb90303e9, 0x52800189),   # mov w9, #12
    (0x3f2da4, 0x390c13e8, 0x29002189),   # stp w9, w8, [x12]
    (0x3f2da8, 0x528000ca, 0x528000c9),   # mov w9, #6
    (0x3f2dac, 0xb903abea, 0x29152189),   # stp w9, w8, [x12, #0xa8]
    (0x3f2db0, 0x390eb3e8, 0x52800389),   # mov w9, #28
    (0x3f2db4, 0x5280042a, 0x2908a189),   # stp w9, w8, [x12, #0x44]
    (0x3f2db8, 0xb90347ea, 0x290ba189),   # stp w9, w8, [x12, #0x5c]
    (0x3f2dbc, 0x390d23e8, 0x52800049),   # mov w9, #2
    (0x3f2dc0, 0x5280004b, 0x2909a189),   # stp w9, w8, [x12, #0x4c]
    (0x3f2dc4, 0xb9034feb, 0x52800309),   # mov w9, #24
    (0x3f2dc8, 0x390d43e8, 0x290aa189),   # stp w9, w8, [x12, #0x54]
    (0x3f2dcc, 0x5280030b, 0x52800129),   # mov w9, #9
    (0x3f2dd0, 0xb90357eb, 0x29122189),   # stp w9, w8, [x12, #0x90]
    (0x3f2dd4, 0x390d63e8, 0x52800229),   # mov w9, #17
    (0x3f2dd8, 0xb9035fea, 0x29132189),   # stp w9, w8, [x12, #0x98]
    (0x3f2ddc, 0x390d83e8, 0x52800289),   # mov w9, #20
    (0x3f2de0, 0xb90393e9, 0x29142189),   # stp w9, w8, [x12, #0xa0]
    (0x3f2de4, 0x390e53e8, 0x29162188),   # stp w8, w8, [x12, #0xb0]
    (0x3f2de8, 0xb9039bea, 0xd503201f),   # nop
    (0x3f2dec, 0x390e73e8, 0xd503201f),   # nop
    (0x3f2df0, 0x528002c9, 0xd503201f),   # nop
    (0x3f2df4, 0xb903a3e9, 0xd503201f),   # nop
    (0x3f2df8, 0x390e93e8, 0xd503201f),   # nop
    (0x3f2dfc, 0xb903b3e8, 0xd503201f),   # nop
    (0x3f2e00, 0x390ed3e8, 0xd503201f),   # nop
    (0x3f2e08, 0x528005a1, 0x52800621),   # 声音文件用的名字：j71b → j81
    # 三个麦克风声音文件名
    (0x3f2e78, 0x91028421, 0x91028821),
    (0x3f2e88, 0x9102d821, 0x91016821),
    _string(0x594090, b"_top_mic_general\0_top_mic_measurement\0", b"_side_mic_general"),
    (0x5940a2, b"top_mic_measurement\0_t", b"_side_mic_measurement\0"),
    _string(0x59405a, b"Bits per sample mismatch between input streams: %u %u\0", b"_side_mic_hearing_accessibility"),
)


class Speaker(speaker.Speaker):
    id = "rootfs.speaker"
    note = "VirtualAudio 补上 J81 的声音通路（17 删了，不改没有声音、音量调不了）"

    def items_for(self, ctx):
        return self.items

    def patch(self, ctx, name, item):
        output = Path(ctx.wk("speaker")) / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(macho_patch.edit((Path(ctx.mount_userland()) / speaker.VIRTUAL_AUDIO).read_bytes(), EDITS, name))
        macho_patch.sign(output, macho_patch.PRESERVE, *macho_patch.PAGE_4K, verify=True)
        return str(output)
