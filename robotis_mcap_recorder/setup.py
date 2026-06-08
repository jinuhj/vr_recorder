from setuptools import find_packages, setup

package_name = 'robotis_mcap_recorder'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='robotis',
    maintainer_email='robotis@robotis.com',
    description='MCAP recorder for ROBOTIS Vuer VR application',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'vr_mcap_recorder=robotis_mcap_recorder.vr_mcap_recorder:main',
            'vr_headset_camera_recorder=robotis_mcap_recorder.vr_headset_camera_recorder:main',
        ],
    },
)
