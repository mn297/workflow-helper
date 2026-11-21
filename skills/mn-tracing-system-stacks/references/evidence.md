# Evidence commands

Read-only commands that show each layer of a Linux system stack. Most run as
a normal user. Record the command next to each fact it gives.

## PCI

| Want | Command |
|---|---|
| Tree from the root complex to every device | `lspci -tv` |
| One device: class, BARs, driver, IRQ | `lspci -vv -s 0a:00.0` (capabilities need root) |
| IDs and class code | `cat /sys/bus/pci/devices/0000:0a:00.0/{vendor,device,class}` |
| MMIO windows (BARs) | `cat /sys/bus/pci/devices/0000:0a:00.0/resource` |
| MSI or MSI-X vectors | `ls /sys/bus/pci/devices/0000:0a:00.0/msi_irqs` |
| Bound driver | `readlink /sys/bus/pci/devices/0000:0a:00.0/driver` |
| IOMMU group (absent means translation is likely off) | `readlink /sys/bus/pci/devices/0000:0a:00.0/iommu_group` |
| Interrupt counts and the CPU that takes them | `grep <driver> /proc/interrupts`, `cat /proc/irq/<n>/effective_affinity_list` |

Interrupt rate: read `/proc/interrupts` twice, 2 s apart, and divide. A
controller shared by several devices gives a rate you cannot pin on one device.

## USB

| Want | Command |
|---|---|
| Bus tree with speed and driver per interface | `lsusb -t` |
| Descriptors: interfaces, alt settings, endpoints, packet size, interval | `lsusb -v -d <vid>:<pid>` |
| Interface match key | `cat /sys/bus/usb/devices/1-2:1.0/modalias` |
| Which driver claims that key | `grep -E '<class pattern>' /lib/modules/$(uname -r)/modules.alias` |
| Driver per interface | `readlink /sys/bus/usb/devices/1-2:1.*/driver` |
| Active alt setting (changes when streaming starts) | `cat /sys/bus/usb/devices/1-2:1.N/bAlternateSetting` |
| Link speed | `cat /sys/bus/usb/devices/1-2/speed` |
| Full sysfs path from the PCI root to the interface | `readlink -f /sys/class/<subsystem>/<name>/device` |

## Kernel drivers and modules

| Want | Command |
|---|---|
| Module dependencies and users | `lsmod`, `modinfo -F depends <module>` |
| Does a kernel function exist (including static ones in modules) | `grep -P '\s<name>(\s\|$)' /proc/kallsyms` |

Module symbols in `/proc/kallsyms` end in a tab and `[module]`, so match
whitespace with `\s`, not a space. Addresses show as zeros without root;
the names are still there.

## Device nodes and udev

| Want | Command |
|---|---|
| Node, major and minor numbers | `ls -l /dev/<subsystem>/` |
| Which driver owns a major number | `cat /proc/devices` |
| udev properties: subsystem, path, tags | `udevadm info /dev/<node>`, `udevadm info /sys/class/<subsystem>/<name>` |
| ACL from the `uaccess` tag | `getfacl -p /dev/<node>` |
| Group membership (the fallback when no active session holds the ACL) | `id` |
| Session state | `loginctl show-session <id> -p Active -p Seat`, `loginctl show-user $USER -p Linger` |
| Which process holds a node open | `fuser -v /dev/<node>` |

## Processes and threads

| Want | Command |
|---|---|
| Loaded libraries and plugins | `awk '{print $6}' /proc/<pid>/maps \| sort -u` |
| Open files, sockets, memfd, eventfd | `ls -l /proc/<pid>/fd` |
| Thread names and scheduling policy | `for t in /proc/<pid>/task/*; do echo "$(cat $t/comm) $(chrt -p ${t##*/})"; done` |
| Unix sockets | `ls -l /run/user/$(id -u)/` |
| Config a daemon reads | `/usr/share/<daemon>/`, `/etc/<daemon>/`, `~/.config/<daemon>/` |

Start the program yourself in the background and capture its pid with `$!`.
`pgrep -f` can match the wrapper shell instead of the program.

## Call stacks

`ptrace_scope=1` (check `/proc/sys/kernel/yama/ptrace_scope`) blocks attaching
to a running process. Start the program as a child of gdb instead:

```bash
cat > bt.gdb <<'EOF'
set pagination off
set confirm off
set debuginfod enabled on
set breakpoint pending on
break <hand_off_function>
commands
  silent
  bt 30
  delete 1
  continue
end
run
EOF
gdb -q -batch -x bt.gdb --args <program> <args>
```

- Put `-iex "set debuginfod enabled on"` before loading a file; `-ex` comes too late
  and gdb answers its own prompt with "no".
- To stop inside a callback whose address arrives as a function argument, break on the
  function that receives it and run `eval "tbreak *%p", <arg_name>` in that
  breakpoint's commands.
- A daemon the user runs cannot be attached. Grade its functions `symbol`: names from
  `strings <lib>.so` (log macros embed `__func__`) or `gdb -batch -ex 'info functions <regex>' <lib>.so`.
- For an interpreter (Python, JS), stop at the native function that calls into it,
  then read the language-level frames from the library source with line numbers.
