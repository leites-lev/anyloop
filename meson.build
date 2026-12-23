project(
	'anyloop',
	'c',
	default_options: ['c_std=gnu17', 'warning_level=3', 'optimization=3']
	#default_options: ['warning_level=everything', 'optimization=3']
	# this is worth occasionally turning on to check
)

c = meson.get_compiler('c')
deps = [
	dependency('json-c'),
	dependency('gsl'),
	dependency('threads'),
	dependency('libusb-1.0'),
	c.find_library('dl')
]

# parport_dac looks here for dac.json (see choose_dac.sh), and names this path
# when it is missing
add_project_arguments(
	'-DAYLP_SOURCE_DIR="@0@"'.format(meson.current_source_dir()),
	language: 'c')

project_source_files = [
	'libaylp/anyloop.c',
	'libaylp/logging.c',
	'libaylp/block.c',
	'libaylp/config.c',
	'libaylp/pretty.c',
	'libaylp/types.c',
	'libaylp/thread_pool.c',
	'libaylp/timing.c',
	'libaylp/xalloc.c',
	'libaylp/profile.c',
	'devices/center_of_mass.c',
	'devices/wfs_com.c',
	'devices/fit_com.c',
	'devices/kdc101.c',
	'devices/tic_t834.c',
	'devices/clamp.c',
	'devices/biquad_filter.c',
	'devices/kalman_filter.c',
	'devices/device.c',
	'devices/delay.c',
	'devices/file_sink.c',
	'devices/logger.c',
	'devices/matmul.c',
	'devices/pid.c',
	'devices/fsp.c',
	'devices/poke.c',
	'devices/remove_piston.c',
	'devices/stop_after_count.c',
	'devices/test_source.c',
	'devices/udp_sink.c',
	'devices/udp_source.c',
	'devices/vonkarman_stream.c',
	'devices/piplate_bridge.c',
	'devices/parport_dac.c',
	'devices/parport_dac_range.c',
	'devices/bode_plot.c',
	'devices/latency_test.c',
	'devices/gain_test.c',
	'devices/prbs_test.c',
	'devices/attenuation_test.c',
	'devices/spiral_search.c'
]

incdir = include_directories('libaylp')

executable('anyloop', project_source_files,
	install: true,
	dependencies: deps,
	include_directories: incdir,
	export_dynamic: true
)

# Unit tests. These link the device sources they exercise directly rather than
# going through the anyloop binary, so they need no camera and no config file --
# `ninja -C build test` is safe to run on any machine.
test_center_of_mass = executable('test_center_of_mass',
	[
		'devices/center_of_mass_test.c',
		'devices/center_of_mass.c',
		'libaylp/logging.c',
		'libaylp/thread_pool.c',
		'libaylp/types.c',
		'libaylp/xalloc.c'
	],
	install: false,
	dependencies: deps,
	include_directories: [incdir, include_directories('devices')]
)
test('center_of_mass', test_center_of_mass)

test_pid_park = executable('test_pid_park',
	[
		'devices/pid_park_test.c',
		'devices/pid.c',
		'libaylp/logging.c',
		'libaylp/types.c',
		'libaylp/xalloc.c'
	],
	install: false,
	dependencies: deps,
	include_directories: [incdir, include_directories('devices')]
)
test('pid_park', test_pid_park)

test_gain_test = executable('test_gain_test',
	[
		'devices/gain_test_test.c',
		'devices/gain_test.c',
		'libaylp/logging.c',
		'libaylp/timing.c',
		'libaylp/xalloc.c'
	],
	install: false,
	dependencies: deps,
	include_directories: [incdir, include_directories('devices')]
)
test('gain_test', test_gain_test)

test_prbs_test = executable('test_prbs_test',
	[
		'devices/prbs_test_test.c',
		'devices/prbs_test.c',
		'libaylp/logging.c',
		'libaylp/xalloc.c'
	],
	install: false,
	dependencies: deps,
	include_directories: [incdir, include_directories('devices')]
)
test('prbs_test', test_prbs_test)

test_fsp_dark = executable('test_fsp_dark',
	[
		'devices/fsp_dark_test.c',
		'devices/fsp.c',
		'libaylp/logging.c',
		'libaylp/timing.c',
		'libaylp/types.c',
		'libaylp/xalloc.c'
	],
	install: false,
	dependencies: deps,
	include_directories: [incdir, include_directories('devices')]
)
test('fsp_dark', test_fsp_dark, timeout: 120)

python = import('python').find_installation('python3')
test('steering_ab_analysis', python,
	args: [files('contrib/data-analysis-tools/test_analyze_steering_ab.py')])

parport_dac_range_test = executable('parport_dac_range_test',
	['devices/parport_dac_range_test.c', 'devices/parport_dac_range.c'],
	install: false,
	include_directories: include_directories('.'))
test('parport_dac_range', parport_dac_range_test)

# includes parport_dac.c itself, to put a simulated board behind its ioctls
parport_dac_dual_test = executable('parport_dac_dual_test',
	['devices/parport_dac_dual_test.c', 'devices/parport_dac_range.c',
		'libaylp/logging.c', 'libaylp/xalloc.c'],
	install: false,
	dependencies: deps,
	include_directories: [incdir, include_directories('devices')])
test('parport_dac_dual', parport_dac_dual_test)

fit_com_test = executable('fit_com_test',
	['devices/fit_com_test.c', 'devices/fit_com.c', 'libaylp/logging.c',
		'libaylp/xalloc.c'],
	install: false,
	dependencies: [dependency('gsl'), dependency('json-c')],
	include_directories: [incdir, include_directories('devices')])
test('fit_com', fit_com_test)

fit_com_bench = executable('fit_com_bench',
	['contrib/diagnostics/benchmark_fit_com.c', 'devices/fit_com.c', 'libaylp/logging.c',
		'libaylp/xalloc.c'],
	install: false,
	dependencies: [dependency('gsl'), dependency('json-c'),
		c.find_library('m', required: false)],
	include_directories: [incdir, include_directories('devices')])

# Standalone offline broadband/dark-frame controller replay.
executable('fsp_replay', 'contrib/diagnostics/fsp_replay.c',
	install: false,
	dependencies: [c.find_library('m', required: false)])

shared_library('plugin_example', 'contrib/anyloop-examples/source/plugin_example.c',
	name_prefix: '',
	install: true,
	install_dir: get_option('libdir') / 'anyloop',
	dependencies: deps,
	include_directories: incdir,
	override_options: 'b_lundef=false'
)

# dac_square: standalone bench tool that puts a square wave on one DAC81404
# channel so the analog rise/fall time can be measured on a scope. Deliberately
# independent of libaylp -- it maps the AX99100 BAR and bit-bangs the frames
# itself, so it needs no anyloop deps, only libm for lround/llround. Built here
# purely so `ninja -C build` covers it; it is not installed, since it is a
# diagnostic you run from the build tree with sudo.
executable('dac_square', 'contrib/camera_pcie_hardware/dac_square.c',
	install: false,
	dependencies: [c.find_library('m', required: false)]
)

# parport_pins: standalone bench tool that parks SCLK/SDIN/SYNC at a static
# level so the DB25 pins can be metered. Same standalone posture as dac_square
# (maps the BAR itself, no libaylp, not installed), and needs no libm.
executable('parport_pins', 'contrib/camera_pcie_hardware/parport_pins.c',
	install: false
)

executable('com_survey',
	['contrib/diagnostics/com_survey.c', 'devices/fit_com.c',
		'libaylp/logging.c', 'libaylp/xalloc.c'],
	install: false,
	dependencies: [dependency('gsl'), dependency('json-c'),
		c.find_library('m', required: false)],
	include_directories: [incdir, include_directories('devices')])

executable('test_wfs_com_rolling_shutter',
	['contrib/diagnostics/test_wfs_com_rolling_shutter.c', 'devices/wfs_com.c',
		'libaylp/logging.c', 'libaylp/xalloc.c'],
	install: false,
	dependencies: [dependency('gsl'), dependency('json-c')],
	include_directories: [incdir, include_directories('devices')])

asi_sdk_dir = '/home/fsl/ASIStudio/lib'
asi_lib = c.find_library('ASICamera2', dirs: [asi_sdk_dir], required: false)
fs = import('fs')
if asi_lib.found() and fs.exists('contrib/camera_pcie_hardware/asi_source.c')
	shared_library('asi_source', 'contrib/camera_pcie_hardware/asi_source.c',
		name_prefix: '',
		install: true,
		install_dir: get_option('libdir') / 'anyloop',
		dependencies: deps + [asi_lib],
		include_directories: [incdir, include_directories('contrib')],
		build_rpath: asi_sdk_dir,
		install_rpath: asi_sdk_dir,
		override_options: 'b_lundef=false'
	)
else
	message('ZWO ASI SDK not found at ' + asi_sdk_dir + '; asi_source will not be built')
endif

# aylp_alsa: soundcard (ALSA playback) actuator plugin, for the AC path of a
# dual-actuator FSM drive. Built only if alsa-lib and the source are present.
alsa_dep = dependency('alsa', required: false)
if alsa_dep.found() and fs.exists('contrib/camera_pcie_hardware/aylp_alsa.c')
	shared_library('aylp_alsa', 'contrib/camera_pcie_hardware/aylp_alsa.c',
		name_prefix: '',
		install: true,
		install_dir: get_option('libdir') / 'anyloop',
		dependencies: deps + [alsa_dep],
		include_directories: [incdir, include_directories('contrib')],
		override_options: 'b_lundef=false'
	)
else
	message('alsa-lib not found; aylp_alsa will not be built')
endif
