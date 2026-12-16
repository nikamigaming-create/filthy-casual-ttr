"""Exercise the game's own pause / quit path in a loaded private session."""
import time


def check(session, ttr, expr, take, ended, return_first=False):
    if expr('GetActiveMenuMode') != 0:
        raise RuntimeError('Expected gameplay before pause')
    ttr('TapKey 1')
    time.sleep(.8)
    scratch = session / 'quit-option.txt'
    at_title = False

    def mode():
        if not at_title:
            return expr('GetActiveMenuMode')
        # After ExitToMainMenu the gameplay plugin no longer polls its
        # mailbox. The native host continues to accept console commands.
        scratch.unlink(missing_ok=True)
        ttr(f'WriteStringToFile "{scratch.as_posix()}" 0 "%g" (GetActiveMenuMode)')
        time.sleep(.08)
        return float(scratch.read_text().strip()) if scratch.is_file() else None

    def label(component):
        scratch.unlink(missing_ok=True)
        query=f'WriteStringToFile "{scratch.as_posix()}" 0 "%z" (GetUIString "{component}/string")'
        if at_title:
            ttr(query)
            time.sleep(.08)
        elif expr(query) != 1:
            return ''
        if not scratch.is_file():
            return ''
        return scratch.read_text(encoding='cp1252', errors='replace').strip()

    def options(branch):
        path = 'StartMenu/NOGLOW_BRANCH/' + branch + '_container'
        items = []
        for index in range(14):
            tile = f'{path}/*:{index}'
            text = label(tile)
            if text:
                items.append((tile, text))
            elif items:
                break
        print('Pause options', branch, [text for _, text in items], flush=True)
        return items

    def choose(branch, names):
        menu = mode()
        if menu != 1013:
            raise RuntimeError(f'Expected StartMenu, got {menu}')
        items = options(branch)
        matches = [(path, text) for path, text in items if text.casefold() in names]
        if len(matches) != 1:
            take('quit-' + branch)
            raise RuntimeError('Cannot identify desktop exit choice in ' + branch)
        path, text = matches[0]
        print('Pause choice', text, flush=True)
        ttr(f'ClickMenuButton "{path}"')

    choose('main', {'quit'})
    time.sleep(.8)
    if return_first:
        choose('confirm', {'main menu'})
        at_title = True
        time.sleep(5)
        for _ in range(8):
            if ended(500):
                raise RuntimeError('Game ended before reaching main menu')
            if mode() != 1013:
                continue
            labels={text.casefold() for _,text in options('main')}
            if 'quit' in labels and 'save' not in labels and ('new' in labels or 'new game' in labels):
                break
        else:
            raise RuntimeError('No verified return to main menu')
        print('Pause exit returned to main menu', flush=True)
        choose('main', {'quit'})
        if ended(1200):
            return
        choose('confirm', {'yes', 'exit game', 'exit to desktop', 'quit to desktop', 'desktop'})
    else:
        choose('confirm', {'exit game', 'exit to desktop', 'quit to desktop', 'desktop'})
    if not ended(20000):
        take('quit-result')
        raise RuntimeError('Pause menu did not end the game')
    print('Pause exit requested through StartMenu', flush=True)
