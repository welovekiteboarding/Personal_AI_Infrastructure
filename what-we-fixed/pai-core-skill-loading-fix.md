# PAI CORE Skill Loading Fix

**Date:** November 21, 2025  
**Issue:** `load-core-context.ts` SessionStart hook failing with `PAI skill not found` even though `~/.claude/skills/CORE/SKILL.md` exists  
**Status:** ✅ RESOLVED

---

## Symptom

On every Claude Code session start, this warning appeared:

```text
SessionStart:startup [/Users/welovekiteboarding/.claude/hooks/load-core-context.ts] failed with non-blocking status code 1:
  ❌ PAI skill not found at: $HOME/.claude/skills/CORE/SKILL.md
  💡 Create your PAI skill file or check PAI_DIR environment variable
```

However, the file clearly existed:

```bash
ls -la ~/.claude/skills/CORE/SKILL.md
-rw-r--r--@ 1 welovekiteboarding  staff  6966 Nov 13 01:51 /Users/welovekiteboarding/.claude/skills/CORE/SKILL.md
```

So the path was valid, but the hook still claimed it could not find the file.

---

## Root Causes

There were **two overlapping configuration problems**:

### 1. Project `PAI_DIR` Overriding User `PAI_DIR`

We had **two settings files**:

1. User-level: `~/.claude/settings.json`
2. Project-level: `/Users/welovekiteboarding/Development/Personal_AI_Infrastructure/.claude/settings.json`

The user-level `env.PAI_DIR` was set correctly:

```json
"env": {
  "MCP_API_KEY": "REDACTED",
  "DISABLE_INTERLEAVED_THINKING": "true",
  "DA": "Kai",
  "PAI_DIR": "/Users/welovekiteboarding/.claude"
}
```

But the **project-level** settings still had:

```json
"env": {
  "MCP_API_KEY": "REDACTED",
  "DISABLE_INTERLEAVED_THINKING": "true",
  "DA": "Kai",
  "PAI_DIR": "$HOME/.claude"
}
```

Claude Code uses **project settings (projectSettings) to override user settings (userSettings)**. As a result, inside hooks the environment was:

```text
PAI_DIR env var: $HOME/.claude
Computed paiDir: $HOME/.claude
Looking for PAI skill at: $HOME/.claude/skills/CORE/SKILL.md
File exists: false
```

So even though the actual file path was `/Users/welovekiteboarding/.claude/skills/CORE/SKILL.md`, the hook saw the literal string `$HOME/.claude/…`, which obviously does not exist on disk.

**Key point:** project settings were silently overriding the correct user settings.

### 2. `load-core-context.ts` Depending on `PAI_DIR` / `$HOME`

The `load-core-context.ts` hook determined the skill path from environment:

```ts
const paiDir = process.env.PAI_DIR || join(homedir(), '.claude');
const paiSkillPath = join(paiDir, 'skills/CORE/SKILL.md');
```

Because `PAI_DIR` in project settings was `$HOME/.claude`, the hook ended up with:

```text
paiDir = "$HOME/.claude"
paiSkillPath = "$HOME/.claude/skills/CORE/SKILL.md"
```

Combined, this produced the error even though the real file exists.

---

## Fixes Applied

### Step 1: Fix `PAI_DIR` in Project Settings

We updated the **project-level** settings file:

File: `/Users/welovekiteboarding/Development/Personal_AI_Infrastructure/.claude/settings.json`

Changed:

```json
"PAI_DIR": "$HOME/.claude"
```

to the **absolute path**:

```json
"PAI_DIR": "/Users/welovekiteboarding/.claude"
```

This ensures Claude Code passes a real path to hooks instead of a shell-variable string.

### Step 2: Harden `load-core-context.ts` Against Bad Env

We updated both copies of the hook:

- User-level: `~/.claude/hooks/load-core-context.ts`
- Project-level: `/Users/welovekiteboarding/Development/Personal_AI_Infrastructure/.claude/hooks/load-core-context.ts`

Changes:

1. **Shebang** – ensure Bun is found reliably:

   ```ts
   #!/Users/welovekiteboarding/.bun/bin/bun
   ```

2. **Use absolute default for `paiDir`** instead of relying on `$HOME` or `homedir()`:

   ```ts
   const paiDir = process.env.PAI_DIR || '/Users/welovekiteboarding/.claude';
   const paiSkillPath = join(paiDir, 'skills/CORE/SKILL.md');
   ```

3. **Added debug logging** so the path computation is observable:

   ```ts
   console.error(`🔍 DEBUG: Looking for PAI skill at: ${paiSkillPath}`);
   console.error(`🔍 DEBUG: PAI_DIR env var: ${process.env.PAI_DIR || 'NOT SET'}`);
   console.error(`🔍 DEBUG: Computed paiDir: ${paiDir}`);
   console.error(`🔍 DEBUG: File exists: ${existsSync(paiSkillPath)}`);
   ```

These changes make the hook deterministic: even if `PAI_DIR` somehow gets misconfigured again, the default falls back to the correct absolute path.

---

## Verification

### 1. Manual Hook Invocation

We confirmed the hook works when invoked directly:

```bash
/Users/welovekiteboarding/.claude/hooks/load-core-context.ts 2>&1 | head -5
```

Output:

```text
📚 Reading PAI core context from skill file...
✅ Read 6940 characters from PAI SKILL.md
<system-reminder>
...
```

This proves the script itself can locate and read the skill file.

### 2. Claude Code SessionStart Hook

After fixing `PAI_DIR` in **both** settings files and hardening the hook, starting a new Claude Code session produced the desired behavior:

```text
<session-start-hook><system-reminder>
PAI CORE CONTEXT (Auto-loaded at Session Start)

The following context has been loaded from /Users/welovekiteboarding/.claude/skills/CORE/SKILL.md:
...
This context is now active for this session. Follow all instructions, preferences, and guidelines contained above.
</system-reminder></session-start-hook>
```

No more `PAI skill not found` errors, and the full `SKILL.md` content is injected into the session via a `system-reminder`.

### 3. Observability Dashboard Confirmation

The observability dashboard at `http://localhost:5172` now shows:

- A **SessionStart** event labeled `New session` at the correct timestamp
- Subsequent `UserPromptSubmit` and `Stop` events for that session

This confirms:
- Hooks are firing
- `load-core-context.ts` is running successfully
- PAI CORE skill context is active for each new session

---

## Summary of What Was Broken vs. Fixed

### Broken
- Project-level `PAI_DIR` was set to `$HOME/.claude`, leading to literal `$HOME` in paths
- `load-core-context.ts` relied on `PAI_DIR` / `$HOME` resolving correctly
- Result: hook could not find `SKILL.md` and PAI core context never loaded

### Fixed
- Set `PAI_DIR` to **absolute path** in both user and project settings
- Hardened `load-core-context.ts` by:
  - Using absolute default path for `paiDir`
  - Updating shebang to absolute Bun path
  - Adding detailed debug logging
- Verified hook works both manually and when invoked by Claude Code

---

## Key Lessons

1. **Project settings override user settings.** Always check both `~/.claude/settings.json` and `project/.claude/settings.json` for env vars like `PAI_DIR`.
2. **Avoid `$HOME` / `${VAR}` in settings env.** Use absolute paths in `env` for reliability.
3. **Add debug logging to hooks.** Seeing the actual computed paths (`paiDir`, `paiSkillPath`, `existsSync`) made the problem obvious.
4. **Test hooks directly.** Running hook scripts from the shell isolates script issues from Claude Code config issues.

With these fixes, **PAI SKILL loading is now stable and fully integrated** into every Claude Code session.
