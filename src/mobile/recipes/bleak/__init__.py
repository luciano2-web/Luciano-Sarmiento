# Adapted from Bleak 3.0.1's python-for-android recipe.
# Upstream: https://github.com/hbldh/bleak/tree/v3.0.1/bleak/backends/p4android/recipes/bleak
# MIT licensed; see THIRD_PARTY_NOTICES.md.
import os
from os.path import join

import sh
from pythonforandroid.recipe import PythonRecipe
from pythonforandroid.toolchain import info, shprint


class BleakRecipe(PythonRecipe):
    # Keep None as required by the upstream p4a recipe. CI/local builds set
    # P4A_bleak_DIR to the checked-out v3.0.1 source tree.
    version = None
    fix_setup_py_version = "bleak v3.0.1"
    url = "git+https://github.com/hbldh/bleak.git"
    depends = ["pyjnius"]
    call_hostpython_via_targetpython = False
    fix_setup_filename = "fix_setup.py"

    def prepare_build_dir(self, arch):
        super().prepare_build_dir(arch)
        build_dir = self.get_build_dir(arch)
        setup_py_path = join(build_dir, "setup.py")
        if not os.path.exists(setup_py_path):
            fix_setup_py_path = join(self.get_recipe_dir(), self.fix_setup_filename)
            with open(fix_setup_py_path, encoding="utf-8") as f:
                contents = f.read()
            with open(setup_py_path, "w", encoding="utf-8") as f:
                f.write(contents.replace("[VERSION]", self.fix_setup_py_version))
        else:
            info("setup.py found in Bleak source; keeping its package metadata")

    def get_recipe_env(self, arch=None, with_flags_in_cc=True):
        env = super().get_recipe_env(arch, with_flags_in_cc)
        env["PYJNIUS_PACKAGES"] = self.ctx.get_site_packages_dir(arch)
        return env

    def postbuild_arch(self, arch):
        super().postbuild_arch(arch)
        info("Copying Bleak Java callback sources")
        source = join(
            self.get_build_dir(arch.arch),
            "bleak",
            "backends",
            "p4android",
            "java",
            ".",
        )
        shprint(sh.cp, "-a", source, self.ctx.javaclass_dir)


recipe = BleakRecipe()
