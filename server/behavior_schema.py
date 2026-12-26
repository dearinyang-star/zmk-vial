"""Properties available in the visual behavior editor."""

TIMING = ['tapping-term-ms', 'quick-tap-ms', 'require-prior-idle-ms', 'flavor', 'retro-tap',
          'hold-while-undecided', 'hold-while-undecided-linger', 'hold-trigger-key-positions', 'hold-trigger-on-release']
MACRO = ['bindings', 'wait-ms', 'tap-ms']
SCHEMAS = {
    'hold-tap': ('Hold-Tap', 2, ['bindings', *TIMING]),
    'tap-dance': ('Tap Dance', 0, ['bindings', 'tapping-term-ms']),
    'mod-morph': ('Mod-Morph', 0, ['bindings', 'mods', 'keep-mods']),
    'sticky-key': ('Sticky Key', 1, ['bindings', 'release-after-ms', 'quick-release', 'lazy', 'ignore-modifiers']),
    'key-repeat': ('Key Repeat', 0, ['usage-pages']),
    'key-toggle': ('Key Toggle', 1, ['toggle-mode']),
    'toggle-layer': ('Toggle Layer', 1, ['toggle-mode', 'locking']),
    'sensor-rotate': ('Encoder rotation', 0, ['bindings', 'tap-ms']),
    'sensor-rotate-var': ('Encoder rotation with parameters', 2, ['bindings', 'tap-ms']),
    'input-two-axis': ('Pointer movement', 1, ['x-input-code', 'y-input-code', 'trigger-period-ms', 'delay-ms',
                                           'time-to-max-speed-ms', 'acceleration-exponent']),
    'mouse-key-press': ('Mouse button', 1, []),
    'soft-off': ('Soft Off', 0, ['hold-time-ms', 'split-peripheral-off-on-press']),
    'caps-word': ('Caps Word', 0, ['continue-list', 'mods']),
    'macro': ('Macro', 0, MACRO),
    'macro-one-param': ('Macro with one parameter', 1, MACRO),
    'macro-two-param': ('Macro with two parameters', 2, MACRO),
    'send-string': ('Send String (experimental firmware)', 0, ['text', 'wait-ms', 'tap-ms', 'charmap']),
}
BOOL_FIELDS = ['retro-tap', 'hold-while-undecided', 'hold-while-undecided-linger', 'hold-trigger-on-release',
               'quick-release', 'lazy', 'ignore-modifiers', 'locking', 'split-peripheral-off-on-press']
BUILTINS = {'mt': 'hold-tap', 'lt': 'hold-tap', 'sk': 'sticky-key', 'sl': 'sticky-key', 'kt': 'key-toggle',
            'tog': 'toggle-layer', 'key_repeat': 'key-repeat', 'caps_word': 'caps-word', 'soft_off': 'soft-off',
            'mmv': 'input-two-axis', 'msc': 'input-two-axis', 'inc_dec_kp': 'sensor-rotate-var', 'gresc': 'mod-morph'}
MACRO_CONTROLS = {'&macro_tap', '&macro_press', '&macro_release', '&macro_wait_time', '&macro_tap_time',
                  '&macro_pause_for_release'}
# Labels provided by the standard ZMK behaviors.dtsi.
RESERVED_LABELS = {*BUILTINS, 'kp', 'trans', 'none', 'mo', 'to', 'bootloader', 'sys_reset', 'bt',
                   'rgb_ug', 'ext_power', 'out', 'bl', 'studio_unlock', 'mkp', 'mkp_input_listener',
                   'mmv_input_listener', 'msc_input_listener', 'macro_param_1to1', 'macro_param_1to2',
                   'macro_param_2to1', 'macro_param_2to2', *(ref[1:] for ref in MACRO_CONTROLS)}
