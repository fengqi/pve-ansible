#!/usr/bin/python

import os
import shlex
import subprocess
from ansible.module_utils.basic import AnsibleModule

def run_command(module, cmd):
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            text=True,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        module.fail_json(msg=f"Command failed: {e.stderr.strip()}", output=f"Running command: {cmd} failed")

def get_vmid(module, name):
    cmd = "pct list"
    output = run_command(module, cmd)

    id_name_map = {}
    for line in output.splitlines()[1:]:  # 跳过表头
        parts = line.split()
        if len(parts) >= 3:
            # pct list 在容器带 Lock 列时为 4 列，Name 始终在最后一列
            id_name_map[parts[-1]] = parts[0]  # Name -> VMID

    if name in id_name_map:
        return id_name_map[name]
    else:
        module.fail_json(msg=f"VM not found: {name}", output=f"VM {name} not found. Run 'pct list' to see available VMs.")

def get_shell(module, vmid):
    cmd = f"pct exec {vmid} -- getent passwd root"
    result = run_command(module, cmd)

    user_info = result.split(":")[-1]
    shell = user_info.split("/")[-1]

    return shell

def file_exists(module, vmid, file_path):
    cmd = f"pct exec {vmid} -- test -f {shlex.quote(file_path)}"
    try:
        subprocess.check_call(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except subprocess.CalledProcessError:
        return False

def push(module, vmid):
    src = module.params['src']
    dest = module.params['dest']


    if not os.path.isfile(src):
        module.fail_json(msg=f"Source file {src} does not exist.")

    cmd = f"pct push {vmid} {src} {dest}"

    extraArgs = module.params['extra_args']
    if extraArgs:
        cmd += f" {extraArgs}"

    result = run_command(module, cmd)
    module.exit_json(changed=True, msg=f"File {src} successfully pushed to {vmid}:{dest}.", output=result, output_lines=result.splitlines())

def pull(module, vmid):
    src = module.params['src']
    dest = module.params['dest']

    if not file_exists(module, vmid, src):
        module.fail_json(msg=f"Source file {src} does not exist in VM {vmid}.")

    cmd = f"pct pull {vmid} {src} {dest}"

    extraArgs = module.params['extra_args']
    if extraArgs:
        cmd += f" {extraArgs}"

    result = run_command(module, cmd)
    module.exit_json(changed=True, msg=f"File {src} successfully pulled from {vmid}:{dest}.", output=result, output_lines=result.splitlines())

def exec(module, vmid):
    extraArgs = module.params['extra_args']

    shell = get_shell(module, vmid)
    # 仅在参数像单个脚本路径时检查容器内文件是否存在，避免把整段命令传给 test -f
    is_script_path = (
        bool(extraArgs)
        and "\n" not in extraArgs
        and not any(c.isspace() for c in extraArgs)
        and file_exists(module, vmid, extraArgs)
    )
    if is_script_path:
        extraArgs = f"-- {shell} {shlex.quote(extraArgs)}"
    else:
        extraArgs = f"-- {shell} -c {shlex.quote(extraArgs)}"

    cmd = f"pct exec {vmid} {extraArgs}"
    result = run_command(module, cmd)
    module.exit_json(changed=True, msg=f"Command {cmd} executed successfully.", output=result, output_lines=result.splitlines())

def start(module, vmid):
    cmd = f"pct start {vmid}"
    extraArgs = module.params['extra_args']
    if extraArgs:
        cmd += f" {extraArgs}"

    result = run_command(module, cmd)
    module.exit_json(changed=True, msg=f"Command {cmd} executed successfully.", output=result, output_lines=result.splitlines())

def shutdown(module, vmid):
    cmd = f"pct shutdown {vmid}"
    extraArgs = module.params['extra_args']
    if extraArgs:
        cmd += f" {extraArgs}"

    result = run_command(module, cmd)
    module.exit_json(changed=True, msg=f"Command {cmd} executed successfully.", output=result, output_lines=result.splitlines())

def main():
    module_args = dict(
        cmd=dict(type='str', required=True),
        host=dict(type='str', default=None),
        vmid=dict(type='str', default=None),
        src=dict(type='str', default=None),
        dest=dict(type='str', default=None),
        extra_args=dict(type='str', default=None)
    )

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=False
        # add_file_common_args=True
    )

    # 调试用
    # file_args = module.load_file_common_arguments(module.params)
    # module.fail_json(msg=f"Debug args", output=module.params)

    vmid = module.params['vmid']
    if not vmid:
        host = module.params['host']
        if not host:
            module.fail_json(msg="Either 'vmid' or 'host' must be provided.")
        vmid = get_vmid(module, host)
    cmd = module.params['cmd']
    match cmd:
        case "push":
            push(module, vmid)
        case "pull":
            pull(module, vmid)
        case "exec":
            exec(module, vmid)
        case "start":
            start(module, vmid)
        case "shutdown":
            shutdown(module, vmid)
        case _:
            module.fail_json(msg=f"Unknown command: {cmd}")

if __name__ == "__main__":
    main()
