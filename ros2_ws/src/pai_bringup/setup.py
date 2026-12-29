# Copyright 2026 Nghiep Pham
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from glob import glob

from setuptools import find_packages, setup

package_name = 'pai_bringup'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*')),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/urdf', glob('urdf/*')),
        ('share/' + package_name + '/worlds', glob('worlds/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Nghiep Pham',
    maintainer_email='65300490+pqnghiep1354@users.noreply.github.com',
    description='pai_bot in a Gazebo world: world, controllers, sensors and launch files.',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'compare_odometry = pai_bringup.compare_odometry:main',
            'drive_distance = pai_bringup.drive_distance:main',
            'drive_route = pai_bringup.drive_route:main',
            'nearest_obstacle = pai_bringup.nearest_obstacle:main',
            'obstacle_in_base = pai_bringup.obstacle_in_base:main',
            'spot_factor = pai_bringup.spot_factor:main',
            'wheel_odometry = pai_bringup.wheel_odometry:main',
        ],
    },
)
