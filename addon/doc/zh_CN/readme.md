# 远程桌面无障碍

* 作者： [Leonard de Ruijter][1]
* 下载[最新稳定版][2]
* NVDA compatibility: 2026.3 and later

RDAccess 插件（Remote Desktop Accessibility，远程桌面无障碍）为 NVDA 添加了对 Microsoft 远程桌面、Citrix、Parallels RAS 或 VMware Horizon 远程会话的支持。
当在客户端和服务器上的 NVDA 中都安装此插件后，服务器上生成的语音和盲文将在客户端计算机上读出和（通过盲文点显器）显示。
这使得管理远程系统如同本地操作般的无缝体验。

## 功能特性

* 支持 Microsoft 远程桌面（包括 Azure 虚拟桌面和 Microsoft 云电脑）、Citrix、Parallels RAS 和 VMware Horizon
* 语音和盲文输出
* 使用 NVDA 的盲文点显器自动检测功能来自动检测远程盲文
* 使用专用的检测进程自动检测远程语音（可在 NVDA 设置对话框中禁用）
* 支持在服务器上运行的 NVDA 便携版（Citrix 需要额外配置）
* 完全支持在客户端上运行的 NVDA 便携版（安装插件无需额外的管理员权限）
* 同时支持多个活动的客户端会话
* NVDA 启动后远程桌面即时可用
* 能够在不离开远程会话的情况下控制特定的语音合成器和盲文点显器设置

## 更新日志

### Version 3.0

* RDAccess 3.0 no longer works with RDAccess 1.x on the other end of the connection. It still works with RDAccess 2.0 and later. This is in line with [NVDA's removal of pickle](https://github.com/nvaccess/nvda/issues/19744).
* The minimum compatible NVDA version is now 2026.3. Removed support for earlier versions.
* Braille gestures that address several cells, such as two routing keys pressed together, now reach the server in full.

### Version 2.1.1

* Starting with version 3, RDAccess on the client will no longer be compatible with version 1 on the server, and vice versa. This is in line with [NVDA's removal of pickle](https://github.com/nvaccess/nvda/issues/19744). Version 2.x is the only version that is compatible with both protocols.
* Updated RD Pipe dependency to version 1.2.1.
* Updated translations.

### 2.1 版

* 来自远程系统的语音会遵循客户端的 NVDA 语音模式。例如，当客户端的语音模式为不朗读时，远程系统也不再朗读。在手动朗读模式下，远程语音仅在远程会话获得焦点时朗读。通过新的客户端选项“传入语音遵循本地语音模式”，您可将手动朗读模式设为不朗读或恢复以前的行为。
* 更新翻译。

### 2.0.5 版

* 修复了在 NVDA 2027.1 上连接关闭时未被清理的问题。除其他影响外，这会导致在远程系统上退出 NVDA 时记录错误。
* 更新了翻译。

### 2.0.4 版

* 适配了 NVDA 2027.1 中引入的 Windows API 变更。
* 将 RD Pipe 依赖项更新到 1.1.0 版。
* 更新了翻译。

### 2.0.3 版

* 客户端上的大写锁定同步现在依赖于 NVDA 2026.3，该版本让 RDAccess 能够区分远程桌面客户端反馈回的大写锁定键按下操作与真实的按键按下操作。因此，即使会话不是全屏模式，但 Windows 组合键应用于远程计算机时，以及当 NVDA 设置“从其他应用程序获取键盘控制权”被禁用时，同步也能正常工作。同步的客户端侧需要 NVDA 2026.3 或更高版本，在旧版 NVDA 上不再可用；服务器侧在所有受支持的版本上均可继续工作。

### 2.0.2 版

* 修复了当两个 NVDA 实例均使用大写锁定键作为 NVDA 键时，客户端与服务器之间大写锁定状态不同步的问题。在全屏会话中快速重复按下大写锁定键不再切换客户端上的大写锁定状态；当在会话中实际切换了大写锁定状态时，客户端现在会在会话失去焦点后立即跟随该状态。此行为由新设置“在客户端与服务器之间同步大写锁定键状态”控制，该设置默认启用，且需要在客户端和服务器端均启用才能正常工作。请注意，如果在客户端禁用了“从其他应用程序获取键盘控制权”设置，大写锁定状态仍可能不同步。

### 2.0.1 版

* 当远程语音自动开启时，现在在切换配置后仍会持续朗读。此前，一旦激活独立配置（例如当您切换到拥有独立配置的应用程序时），NVDA 会立即回退到您配置的合成器。
* 将“连接丢失后自动恢复远程语音”选项重命名为“可用时自动切换到远程语音”，该名称更准确地描述了其功能。
* 修复了在使用远程合成器时启用自动语言切换的情况下，远程系统上频繁出现错误的问题。现在，对不支持的语言的报告会反映客户端语音合成器所支持的语言。
* 在 ARM64 版本的 Windows 上，在 x64 仿真下运行的远程桌面客户端现在可以使用 RDAccess。
* 适配了 NVDA 2026.3 中引入的盲文输入更改。

### 2.0 版

* 来自远程系统的语音和盲文现在能更快地呈现，这使得在远程会话中工作感觉响应更迅速。
* 当启动远程服务器实例的 NVDA 时，现在在远程会话连接后立即显示盲文，而不再需要等到首次按键或焦点更改后才显示。
* 修复了在会话断开连接期间切换离开远程合成器或盲文点显器时发生的卡死问题。
* RDAccess 现在使用一种基于 NVDA 内置远程访问所使用协议的新协议来交换语音和盲文。该协议更加稳健，不再依赖可能被受感染的远程系统滥用的 pickle 格式。协议版本会自动选择，因此运行不同版本 RDAccess 的客户端和服务器仍可协同工作。
* 最低兼容的 NVDA 版本现在为 2026.1。移除了对更早版本的支持。
* 适配了 NVDA 2026.3 中引入的盲文更改。
* 将 RD Pipe 依赖项更新到 0.9.0 版本。
* RDAccess 现在采用 GNU 通用公共许可证第 2 版或更高版本进行授权。

### 1.7.1 版

* 希望修复了 rd_pipe 中导致创建错误虚拟通道的一个错误。

### 1.7 版

* 移除了安全桌面支持。
* 添加了一个客户端选项“传入语音音高变化百分比”，用于改变来自远程 NVDA 的语音音高，使远程语音和本地语音在听觉上可区分。

### 1.6 版

* 记录并改进了 Parallels RAS 支持。
* NVDA 的最低版本要求现在是 2025.1。已删除对早期版本的支持。
* 更新了 RdPipe 依赖项。
* 添加了配置 RdPipe 日志级别的选项。
* 添加了 RdPipe 日志查看器，可从设置面板中打开。
* 改进了卸载行为（当 Citrix 不可用时，不再引发错误或删除 Citrix 支持）。

### 1.5 版

* 在 RDAccess 设置面板中添加了一个按钮，用于创建调试诊断报告 [#23](https://github.com/leonardder/rdAccess/pull/23)。
* 在 NVDA 2025.1 及更高版本中支持多行盲文点显器 [#19](https://github.com/leonardder/rdAccess/pull/13)。
* 最低兼容 NVDA2024.1。移除了对旧版的支持。
* 添加了客户端连接通知 [#25](https://github.com/leonardder/rdAccess/pull/25)。
* 更新了RdPipe依赖项。
* 更新了翻译。

### 1.4 版

* 初始稳定版。

### 1.3 版

* 修复了盲文点显器的手势故障。

### 1.2 版

* 使用 Ruff (https://github.com/astral-sh/ruff) 作为格式化工具和代码检查工具。[#13](https://github.com/leonardder/rdAccess/pull/13)。
* 修复了客户端 NVDA 在服务器暂停语音时产生错误的问题。
* 修复了对`winAPI.secureDesktop.post_secureDesktopStateChange`的支持。
* 改进服务器端的驱动程序初始化。

### 1.1 版

* 增加了对 NVDA 2023.3 风格设备注册的支持，以便自动检测盲文点显器。[#11](https://github.com/leonardder/rdAccess/pull/11)
* 增加了对 NVDA 2024.1 Alpha 的 `winAPI.secureDesktop.post_secureDesktopStateChange` 扩展点的支持。[#12](https://github.com/leonardder/rdAccess/pull/12)

### 1.0 版本

初始稳定版本。

## 开始使用

1. 在客户端和服务器上的 NVDA 中都安装 RDAccess。
1. 远程系统应自动使用本地语音合成器开始朗读。
   如果未能自动朗读，请在服务器上的 NVDA 实例中，从 NVDA  的语音合成器选择对话框中选择远程语音合成器。
1. 要使用盲文，请使用盲文点显器选择对话框启用盲文点显器自动检测。

## 配置

安装后，可以通过 NVDA 的设置面板设置 RDAccess 插件。
可以从 NVDA 菜单中选择“选项”>“设置...”找到 RDAccess 设置类别。

此面板包含以下设置：

### 为以下项启用远程桌面无障碍

此复选框列表控制插件的操作模式。
请在以下选项中选择：

* 传入连接（远程桌面服务器）：如果当前 NVDA 实例运行在远程桌面服务器上，请选择此选项。
* 传出连接（远程桌面客户端）：如果当前 NVDA 实例运行在连接到一个或多个服务器的远程桌面客户端上，请选择此选项。

为确保顺利开始使用插件，默认情况下所有选项均已启用。
但是，我们鼓励您根据实际情况禁用服务器或客户端模式。

### 在客户端与服务器之间同步大写锁定键状态

当客户端和服务器均以大写锁定键作为 NVDA 键运行 NVDA 时，大写锁定状态可能会不同步，因为远程桌面客户端在捕获键盘时（例如在全屏会话中），会将大写锁定键的按下事件反馈回客户端系统。
当在客户端启用此选项时，这些反馈回的大写锁定键按下操作将不再切换客户端上的大写锁定状态。
当在服务器端启用此选项时，服务器会将其大写锁定状态报告给客户端，客户端将在远程会话失去焦点时立即应用该状态。
为确保正确行为，此选项需要在客户端和服务器端均启用；默认情况下，两端均处于启用状态。

请注意，当远程桌面会话窗口处于焦点时，由其他软件（如 NVDA 远程访问）发送的大写锁定键按下操作在客户端同样会被抑制。

### 连接丢失后自动恢复远程语音

此选项仅在服务器模式下可用。
它确保当远程语音合成器处于活动状态且连接丢失时，连接将自动重新建立，类似于盲文点显器的自动检测。
当远程语音以此方式激活时，您配置的合成器将保持原样不受影响，切换配置时也不再回退到该合成器。

此选项默认启用。
如果远程桌面服务器没有音频输出，强烈建议保持此选项启用。

### 允许远程系统控制驱动程序设置

在客户端启用此选项后，您可以从远程系统控制驱动程序设置（例如语音合成器的语音和音高）。
在远程系统上所做的更改将自动反映在本地。

### 退出 NVDA 时保持客户端支持

此客户端选项在 NVDA 安装版上可用，其可确保即使 NVDA 未运行时，NVDA 的客户端部分也会加载到您的远程桌面客户端中。

要使用 RDAccess 的客户端部分，需要在 Windows 注册表中进行更改。
该插件确保这些更改在当前用户的配置文件下进行，无需管理员权限。
因此，NVDA 可以在加载时自动应用必要的更改，并在退出 NVDA 时撤销这些更改，从而确保与 NVDA 便携版兼容。

此选项默认禁用。
但是，如果您运行的是安装版并且是系统的唯一用户，建议启用此选项，以便在 NVDA 启动后连接到远程系统时能顺利操作。

### 启用默认远程桌面支持

此选项默认启用，确保在启动 NVDA 时，RDAccess 的客户端部分会加载到 Microsoft 远程桌面 客户端  (mstsc) 中。
这也是 VMware Horizon、Parallels RAS、Azure Virtual Desktop 等虚拟化平台的必需项。
除非启用了持久客户端支持，否则通过此选项所做的更改将在退出 NVDA 时自动撤销。

### 启用 Citrix Workspace 支持

此选项默认启用，确保在启动 NVDA 时，RDAccess 的客户端部分会加载到 Citrix Workspace 应用中。
除非启用了持久客户端支持，否则通过此选项所做的更改将在退出 NVDA 时自动撤销。

此选项仅在以下条件下可用：

* 已安装 Citrix Workspace。
  请注意，由于应用本身的限制，不支持该应用的 Windows 应用商店版本。
* 可以在当前用户上下文中注册 RDAccess。
  安装该应用后，您必须启动一次远程会话才能启用此功能。

### 连接状态变更通知

此组合框允许您控制远程系统打开或关闭远程语音或盲文连接时收到的通知。
您可以选择：

* 关闭（无通知）
* 消息（例如：“远程盲文设备已连接”）
* 声音
* 消息和声音

### 传入语音音高变化百分比

此客户端选项用于改变当语音来自远程 NVDA 时在本地呈现的语音音高，使远程语音和本地语音在听觉上可区分。

该值为 -100 到 100 之间的百分比。
正值提高音高，负值降低音高。
值为 0 时禁用音高变化。
默认值为 10。

此音高变化仅在本地合成器支持音高命令时生效；不支持音高调整的合成器不受影响。

### 传入语音遵循本地语音模式

此客户端选项控制来自远程系统的语音是否遵循客户端的 NVDA 语音模式。
您可选择：

* 否：远程语音在客户端的所有语音模式下都会被朗读。
* 是，手动朗读模式且远程会话获得焦点时仍朗读（默认）
* 是，手动朗读模式时不朗读

当远程语音遵循客户端的语音模式时，语音模式的工作方式如下：

* 朗读：远程语音会被朗读。
* 手动朗读：取决于所选选项，远程语音仅在远程会话获得焦点时朗读，或者完全不朗读。
* 提示音：NVDA 会发出提示音而非朗读远程语音。
* 不朗读：远程语音不会被朗读。

来自远程系统的声音和提示音在所有语音模式下都会播放。

服务器上的 NVDA 语音模式也同样适用。
只有当两端语音模式都允许时，远程语音才会被朗读。
例如，当服务器上的语音设置为手动朗读，而客户端设置为朗读时，远程系统仅手动朗读。

### 打开诊断报告

此按钮打开一个可浏览的消息，其中包含 JSON 格式的输出，其中包含多个诊断信息，这些信息可能有助于调试。
当您[在 GitHub 上提交问题][4]时，可能会要求您提供此报告。

## Citrix 特定说明

使用 RDAccess 与 Citrix Workspace 应用时，有一些重要的注意事项：

### 客户端要求

1. 不支持 Windows 应用商店版本的应用。
1. 安装 Citrix Workspace 后，您需要启动一次远程会话以让 RDAccess  进行注册。
   这是因为该应用程序在初始会话设置期间会将系统设置复制到用户设置。
   在此之后，RDAccess 才能在当前用户上下文中自注册。

### 服务端要求

在 Citrix Virtual Apps and Desktops 2109 中，Citrix 启用了所谓的虚拟通道允许列表，默认情况下限制了第三方虚拟通道，包括 RDAccess 所需的通道。
有关更多信息，[请参阅此 Citrix 博客文章](https://www.citrix.com/blogs/2021/10/14/virtual-channel-allow-list-now-enabled-by-default/)。

明确允许 RDAccess 所需的 RdPipe 通道尚未经过测试。
目前，最好完全禁用该允许列表。
如果您的系统管理员有疑虑，请随时[在此处提出问题][3]。

## 问题与贡献

要报告问题或做出贡献，请参阅 [Github 上的问题页面][3]。

## 外部组件

此插件依赖于[RD Pipe][4]，这是一个用 Rust 编写的库，为远程桌面客户端提供支持。
RD Pipe 作为此插件的一部分，根据[GNU Affero 通用公共许可证第 3 版][5]的条款进行再分发。

## Related Projects

[nvda-rdp-linux][7] brings RDAccess to Linux, on both sides of a remote desktop connection:

* On a Linux client using FreeRDP or Remmina, you get the speech and braille of NVDA on a Windows remote system.
* On a Linux server running GNOME, Orca's speech and braille go to NVDA with RDAccess on a Windows client.

This experimental project is maintained independently of RDAccess.
Report issues with it on its own issue tracker.

[1]: https://github.com/leonardder/

[2]: https://www.nvaccess.org/addonStore/legacy?file=rdAccess

[3]: https://github.com/leonardder/rdAccess/issues/1

[4]: https://github.com/leonardder/rdAccess/issues

[5]: https://github.com/leonardder/rd_pipe-rs

[6]: https://github.com/leonardder/rd_pipe-rs/blob/master/LICENSE

[7]: https://github.com/pcressant/nvda-rdp-linux
