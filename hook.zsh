# Source near the top of ~/.zshrc. Resolve the program relative to this file,
# including when the hook itself is symlinked. Do not add a checkout to PATH.
if [[ $OSTYPE == darwin* && -o interactive && -t 0 &&
      ( ${TERM_PROGRAM-} == ghostty || -n ${GHOSTTY_RESOURCES_DIR-} ) &&
      -z ${SSH_CONNECTION-}${SSH_TTY-}${TMUX-}${STY-}${ZSH_EXECUTION_STRING-} ]]; then
  typeset -g _ghostbg_executable="${${(%):-%x}:A:h}/ghostbg"
  function ghostbg { "$_ghostbg_executable" "$@" }
  if [[ -n ${GHOSTTY_SURFACE_ID-} && -x $_ghostbg_executable ]]; then
    "$_ghostbg_executable" --startup </dev/null >/dev/null 2>&1 || true
  fi
fi
