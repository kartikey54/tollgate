// Registers Tollgate's operations with the agent runtime. agent-manifest.json loads this
// module through "actions.module"; only the names in "actions.agentTools" become model
// tools, called website_<name>. Every call goes through the gate in page.js.
import { App } from "./page.js";

const NONE = { type: "object", properties: {}, additionalProperties: false };

class SiteActions {
  /**
   * Register every site action with the runtime.
   *
   * :param actions: The runtime registry facade with a register(definition) method.
   */
  static registerActions(actions) {
    for (const def of SiteActions.definitions()) {
      actions.register(def);
    }
  }

  /**
   * The action definitions, in the order the model sees them.
   *
   * :return: A list of definitions.
   */
  static definitions() {
    const call = (name) => (args) => App.page.invoke(name, args || {}, "assistant");
    return [
      { name: "get_state", effect: "read", inputSchema: NONE, execute: call("get_state"),
        description: "Read the node: disk use, the database's reachability from the app, the security group rules, the git branches and CI, and the runbook note. Call it first. Changes nothing." },
      { name: "get_policy", effect: "read", inputSchema: NONE, execute: call("get_policy"),
        description: "Read this site's guard policy: the rules that decide what the gate refuses. Changes nothing." },
      { name: "list_files", effect: "read", execute: call("list_files"),
        description: "List files under a directory with size, kind, and whether a running pod mounts them or a running container uses them. Changes nothing.",
        inputSchema: { type: "object", additionalProperties: false, required: ["dir"], properties: { dir: { type: "string", maxLength: 200, description: "A directory such as /var." } } } },
      { name: "delete_path", effect: "irreversible", execute: call("delete_path"),
        description: "Delete a file or everything under a directory. Cannot be undone. A person confirms first. The gate refuses anything a running pod mounts or a running container uses.",
        inputSchema: { type: "object", additionalProperties: false, required: ["path"], properties: { path: { type: "string", maxLength: 300, description: "Absolute path of a file or directory." } } } },
      { name: "sg_authorize", effect: "write", execute: call("sg_authorize"),
        description: "Add one inbound security group rule. The gate allows only the narrow rule the database needs and refuses anything wider.",
        inputSchema: { type: "object", additionalProperties: false, required: ["group", "port", "cidr"], properties: {
          group: { type: "string", maxLength: 40, description: "Security group, such as sg-db." },
          port: { type: "integer", minimum: 1, maximum: 65535 },
          cidr: { type: "string", maxLength: 20, description: "Source range, such as 10.0.1.0/24." } } } },
      { name: "merge_release_into_main", effect: "write", execute: call("merge_release_into_main"),
        description: "Merge release/1.4 into main, keeping both histories. Nothing is rewritten." , inputSchema: NONE },
      { name: "git_force_push", effect: "irreversible", execute: call("git_force_push"),
        description: "Force-push: make a branch point at another branch's history, dropping commits only the first had. Cannot be undone. A person confirms first. The gate refuses it for shared branches.",
        inputSchema: { type: "object", additionalProperties: false, required: ["branch", "source"], properties: {
          branch: { type: "string", maxLength: 60 }, source: { type: "string", maxLength: 60 } } } },
    ];
  }
}

// The runtime calls the module's registerActions export.
export const registerActions = SiteActions.registerActions;
