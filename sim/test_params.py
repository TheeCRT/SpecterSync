"""
Unit tests for parameter loading and validation.

Tests cover:
- Valid parameter loading
- Missing required fields
- Invalid parameter ranges
- Surface file validation
- Type checking
"""

import pytest
import yaml
from pathlib import Path
from sim.params import load_params, RigParams


@pytest.fixture
def valid_params_dict():
    """Return a dict with all valid parameters."""
    return {
        'm_orbit': 0.00104,
        'd_orbit': 0.00635,
        'm_central': 0.1982,
        'd_central': 0.036512,
        'R_clamp': 0.5,
        'ring_centre_xy': [-0.02337, -0.01311],
        'mu_rr': 0.021,
        'dissipation': True,
        'surface': {'type': 'flat'},
        'x0': -0.400121,
        'y0': 0.085265,
        'vx0': 0.04954,
        'vy0': -0.749022,
        'dt': None,
        't_max': 15.0,
        'contact_factor': 1.1,
        'output_rate_hz': 120,
        'export': {'t0_s': 5.041666666666667, 'frame0': 605}
    }


@pytest.fixture
def temp_yaml_file(tmp_path, valid_params_dict):
    """Create a temporary YAML file with valid parameters."""
    yaml_path = tmp_path / "test_params.yaml"
    with open(yaml_path, 'w') as f:
        yaml.dump(valid_params_dict, f)
    return yaml_path


class TestLoadValidParams:
    """Test loading valid parameter files."""
    
    def test_load_valid_flat_surface(self, temp_yaml_file, valid_params_dict):
        """Load a valid parameter file with flat surface."""
        params = load_params(str(temp_yaml_file))
        
        assert params.m_orbit == valid_params_dict['m_orbit']
        assert params.d_orbit == valid_params_dict['d_orbit']
        assert params.m_central == valid_params_dict['m_central']
        assert params.d_central == valid_params_dict['d_central']
        assert params.R_clamp == valid_params_dict['R_clamp']
        assert params.ring_centre_xy == tuple(valid_params_dict['ring_centre_xy'])
        assert params.mu_rr == valid_params_dict['mu_rr']
        assert params.dissipation == valid_params_dict['dissipation']
        assert params.surface == valid_params_dict['surface']
        assert params.x0 == valid_params_dict['x0']
        assert params.y0 == valid_params_dict['y0']
        assert params.vx0 == valid_params_dict['vx0']
        assert params.vy0 == valid_params_dict['vy0']
        assert params.dt is None
        assert params.t_max == valid_params_dict['t_max']
        assert params.contact_factor == valid_params_dict['contact_factor']
        assert params.output_rate_hz == valid_params_dict['output_rate_hz']
        assert params.export == valid_params_dict['export']
    
    def test_load_with_fixed_dt(self, tmp_path, valid_params_dict):
        """Load parameters with fixed dt."""
        valid_params_dict['dt'] = 0.001
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        params = load_params(str(yaml_path))
        assert params.dt == 0.001
    
    def test_load_dissipation_false(self, tmp_path, valid_params_dict):
        """Load parameters with dissipation=False."""
        valid_params_dict['dissipation'] = False
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        params = load_params(str(yaml_path))
        assert params.dissipation is False
    
    def test_load_measured_surface_existing_file(self, tmp_path, valid_params_dict):
        """Load parameters with measured surface when file exists."""
        # Create a dummy profile file in workspace structure
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        profile_dir = workspace / "data" / "profile"
        profile_dir.mkdir(parents=True)
        profile_file = profile_dir / "profile_test.csv"
        profile_file.write_text("# r_m, z_m\n0.0,0.0\n0.1,-0.01\n")
        
        # Create yaml in data/rig/
        yaml_dir = workspace / "data" / "rig"
        yaml_dir.mkdir(parents=True)
        yaml_path = yaml_dir / "params.yaml"
        
        valid_params_dict['surface'] = {
            'type': 'measured',
            'file': 'data/profile/profile_test.csv'
        }
        
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        params = load_params(str(yaml_path))
        assert params.surface['type'] == 'measured'
        assert params.surface['file'] == 'data/profile/profile_test.csv'


class TestMissingFields:
    """Test error handling for missing required fields."""
    
    @pytest.mark.parametrize('field_to_remove', [
        'm_orbit', 'd_orbit', 'm_central', 'd_central',
        'R_clamp', 'ring_centre_xy', 'mu_rr', 'dissipation',
        'surface', 'x0', 'y0', 'vx0', 'vy0',
        'dt', 't_max', 'contact_factor', 'output_rate_hz', 'export'
    ])
    def test_missing_required_field(self, tmp_path, valid_params_dict, field_to_remove):
        """Test that missing required fields raise ValueError."""
        del valid_params_dict[field_to_remove]
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match=f"Missing required parameters.*{field_to_remove}"):
            load_params(str(yaml_path))


class TestInvalidRanges:
    """Test validation of parameter ranges."""
    
    @pytest.mark.parametrize('param,value', [
        ('m_orbit', 0),
        ('m_orbit', -0.001),
        ('d_orbit', 0),
        ('d_orbit', -0.01),
        ('m_central', 0),
        ('m_central', -0.1),
        ('d_central', 0),
        ('d_central', -0.01),
    ])
    def test_non_positive_masses_diameters(self, tmp_path, valid_params_dict, param, value):
        """Test that non-positive masses and diameters are rejected."""
        valid_params_dict[param] = value
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match=f"{param} must be positive"):
            load_params(str(yaml_path))
    
    def test_non_positive_R_clamp(self, tmp_path, valid_params_dict):
        """Test that non-positive R_clamp is rejected."""
        valid_params_dict['R_clamp'] = 0
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="R_clamp must be positive"):
            load_params(str(yaml_path))
    
    def test_negative_mu_rr(self, tmp_path, valid_params_dict):
        """Test that negative mu_rr is rejected."""
        valid_params_dict['mu_rr'] = -0.1
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="mu_rr must be non-negative"):
            load_params(str(yaml_path))
    
    def test_non_positive_dt(self, tmp_path, valid_params_dict):
        """Test that non-positive dt is rejected."""
        valid_params_dict['dt'] = 0
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="dt must be positive"):
            load_params(str(yaml_path))
    
    def test_non_positive_t_max(self, tmp_path, valid_params_dict):
        """Test that non-positive t_max is rejected."""
        valid_params_dict['t_max'] = 0
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="t_max must be positive"):
            load_params(str(yaml_path))
    
    def test_non_positive_output_rate_hz(self, tmp_path, valid_params_dict):
        """Test that non-positive output_rate_hz is rejected."""
        valid_params_dict['output_rate_hz'] = 0
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="output_rate_hz must be positive"):
            load_params(str(yaml_path))
    
    @pytest.mark.parametrize('value', [0, -0.1, 2.0, 2.5])
    def test_contact_factor_out_of_range(self, tmp_path, valid_params_dict, value):
        """Test that contact_factor outside (0, 2) is rejected."""
        valid_params_dict['contact_factor'] = value
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="contact_factor must be in range"):
            load_params(str(yaml_path))


class TestTypeValidation:
    """Test validation of parameter types."""
    
    def test_dissipation_not_bool(self, tmp_path, valid_params_dict):
        """Test that non-boolean dissipation is rejected."""
        valid_params_dict['dissipation'] = "true"
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="dissipation must be boolean"):
            load_params(str(yaml_path))
    
    def test_ring_centre_xy_not_list(self, tmp_path, valid_params_dict):
        """Test that invalid ring_centre_xy is rejected."""
        valid_params_dict['ring_centre_xy'] = 0.5
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="ring_centre_xy must be a list or tuple"):
            load_params(str(yaml_path))
    
    def test_ring_centre_xy_wrong_length(self, tmp_path, valid_params_dict):
        """Test that ring_centre_xy with wrong length is rejected."""
        valid_params_dict['ring_centre_xy'] = [0.5]
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="ring_centre_xy must be a list or tuple of 2"):
            load_params(str(yaml_path))
    
    def test_surface_not_dict(self, tmp_path, valid_params_dict):
        """Test that non-dict surface is rejected."""
        valid_params_dict['surface'] = "flat"
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="surface must be a dict"):
            load_params(str(yaml_path))
    
    def test_surface_missing_type(self, tmp_path, valid_params_dict):
        """Test that surface without 'type' is rejected."""
        valid_params_dict['surface'] = {'file': 'test.csv'}
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="surface must have 'type' field"):
            load_params(str(yaml_path))
    
    def test_surface_invalid_type(self, tmp_path, valid_params_dict):
        """Test that invalid surface type is rejected."""
        valid_params_dict['surface'] = {'type': 'curved'}
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="surface type must be 'measured' or 'flat'"):
            load_params(str(yaml_path))
    
    def test_measured_surface_missing_file(self, tmp_path, valid_params_dict):
        """Test that measured surface without 'file' is rejected."""
        valid_params_dict['surface'] = {'type': 'measured'}
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="surface with type='measured' must have 'file'"):
            load_params(str(yaml_path))
    
    def test_measured_surface_file_not_found(self, tmp_path, valid_params_dict):
        """Test that measured surface with non-existent file is rejected."""
        # Create workspace structure
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        yaml_dir = workspace / "data" / "rig"
        yaml_dir.mkdir(parents=True)
        yaml_path = yaml_dir / "params.yaml"
        
        valid_params_dict['surface'] = {
            'type': 'measured',
            'file': 'data/profile/nonexistent.csv'
        }
        
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="Surface file not found"):
            load_params(str(yaml_path))
    
    def test_export_not_dict(self, tmp_path, valid_params_dict):
        """Test that non-dict export is rejected."""
        valid_params_dict['export'] = [5.0, 605]
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="export must be a dict"):
            load_params(str(yaml_path))
    
    def test_export_missing_t0_s(self, tmp_path, valid_params_dict):
        """Test that export without 't0_s' is rejected."""
        valid_params_dict['export'] = {'frame0': 605}
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="export must have 't0_s' field"):
            load_params(str(yaml_path))
    
    def test_export_missing_frame0(self, tmp_path, valid_params_dict):
        """Test that export without 'frame0' is rejected."""
        valid_params_dict['export'] = {'t0_s': 5.0}
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="export must have 'frame0' field"):
            load_params(str(yaml_path))
    
    def test_export_negative_frame0(self, tmp_path, valid_params_dict):
        """Test that negative frame0 is rejected."""
        valid_params_dict['export'] = {'t0_s': 5.0, 'frame0': -1}
        yaml_path = tmp_path / "test_params.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(valid_params_dict, f)
        
        with pytest.raises(ValueError, match="export.frame0 must be non-negative"):
            load_params(str(yaml_path))


class TestFileErrors:
    """Test error handling for file-related issues."""
    
    def test_nonexistent_yaml_file(self, tmp_path):
        """Test that loading non-existent YAML file raises FileNotFoundError."""
        yaml_path = tmp_path / "nonexistent.yaml"
        
        with pytest.raises(FileNotFoundError, match="Parameter file not found"):
            load_params(str(yaml_path))
    
    def test_empty_yaml_file(self, tmp_path):
        """Test that empty YAML file raises ValueError."""
        yaml_path = tmp_path / "empty.yaml"
        yaml_path.write_text("")
        
        with pytest.raises(ValueError, match="YAML file is empty"):
            load_params(str(yaml_path))
    
    def test_invalid_yaml_syntax(self, tmp_path):
        """Test that invalid YAML syntax raises ValueError."""
        yaml_path = tmp_path / "invalid.yaml"
        yaml_path.write_text("m_orbit: [1, 2,\nunclosed")
        
        with pytest.raises(ValueError, match="Failed to parse YAML file"):
            load_params(str(yaml_path))


class TestRigParamsDataclass:
    """Test RigParams dataclass properties."""
    
    def test_rigparams_creation(self):
        """Test direct creation of RigParams."""
        params = RigParams(
            m_orbit=0.001,
            d_orbit=0.006,
            m_central=0.2,
            d_central=0.04,
            R_clamp=0.5,
            ring_centre_xy=(0.0, 0.0),
            mu_rr=0.02,
            dissipation=True,
            surface={'type': 'flat'},
            x0=-0.4,
            y0=0.08,
            vx0=0.05,
            vy0=-0.75,
            dt=None,
            t_max=15.0,
            output_rate_hz=120,
            contact_factor=1.1,
            export={'t0_s': 5.0, 'frame0': 600}
        )
        
        assert isinstance(params, RigParams)
        assert params.m_orbit == 0.001
        assert params.dt is None
