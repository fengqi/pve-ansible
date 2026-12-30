#!/usr/bin/python

from ansible.plugins.action import ActionBase


class ActionModule(ActionBase):
    """在调用 pct 模块前默认注入 inventory_hostname 及对应的 vmid。"""

    def run(self, tmp=None, task_vars=None):
        if task_vars is None:
            task_vars = {}

        result = super().run(tmp, task_vars)
        del tmp

        module_args = self._task.args.copy()
        inventory_host = task_vars.get("inventory_hostname")
        if not module_args.get("host"):
            module_args["host"] = inventory_host

        # 仅在目标主机为当前 inventory 主机时透传 vmid，避免显式跨容器操作时命中错误的 vmid
        if not module_args.get("vmid") and module_args.get("host") == inventory_host:
            vmid = task_vars.get("vmid")
            if vmid is not None:
                module_args["vmid"] = str(vmid)

        result.update(
            self._execute_module(
                module_name="pct",
                module_args=module_args,
                task_vars=task_vars,
            )
        )
        return result
