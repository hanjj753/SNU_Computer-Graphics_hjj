"""Wet-interface topology and energy checks independent of the photo fit."""

import sys
import unittest
import copy
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'code'))
from bvh import intersect
from rough_dielectric import visible_ggx_normal
from sampling import dielectric, dot, sample_seed
from scene import _box_faces, load_obj, load_scene
from cup_geometry import build_cup_mesh
from water_surface import build_water_volume, build_water_surface
from tracer import medium_transition, shadow_transmittance, trace_path, update_media, texture_color
from test_raytracer import diagnostic_scene, horizontal_quad


class WetRoughCupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene, cls.config, cls.info = load_scene()

    def test_wet_wall_has_no_intermediate_air_transition(self):
        scene = self.scene
        names = self.info['materials']
        origin, direction = (.2,.2,-1.803), (1.,0.,0.)
        stack, size = np.empty(32,dtype=np.int32), 0
        transitions = []
        boundaries = 0
        for _ in range(12):
            t, hit, _, _, _ = intersect(origin,direction,scene,True)
            if hit < 0 or origin[0]+t > 1.2:
                break
            mid = scene.material_ids[hit]
            self.assertIn(names[mid], ('plastic','water'))
            entering = dot(direction,scene.geometric_normals[hit]) < 0
            ei,et,remove = medium_transition(stack,size,mid,entering,scene.materials)
            if ei != et:
                transitions.append((ei,et))
            boundaries += 1
            size = update_media(stack,size,mid,entering,remove)
            origin = (origin[0]+t+8e-6,origin[1],origin[2])
        np.testing.assert_allclose(transitions,[(1,1.49),(1.49,1.333),(1.333,1.49),(1.49,1)])
        self.assertEqual(boundaries,6)
        self.assertEqual(size,0)

    def test_null_overlap_does_not_apply_a_second_matte_coating(self):
        mats = np.zeros((2,18))
        mats[:,5],mats[:,6],mats[:,10] = 1,[1.49,1.333],-1
        mats[0,14] = .25
        scene = diagnostic_scene(self.scene,[(horizontal_quad(.5,10,True),0),
                                             (horizontal_quad(.3,10,True),1),
                                             (horizontal_quad(.2,10,False),0),
                                             (horizontal_quad(-.3,10,False),1)],mats)
        flags=np.array([1,1,1,1,1,1,0,0,1],dtype=np.int64)
        trans,_,_=shadow_transmittance((0.,1.,0.),(0.,-1.,0.),3.,scene,flags,np.empty(16,dtype=np.int32),0)
        expected=.75
        for ei,et in ((1,1.49),(1.49,1.333),(1.333,1)):
            expected*=1-((ei-et)/(ei+et))**2
        np.testing.assert_allclose(trans,expected,rtol=1e-12)

    def test_rough_glass_white_furnace_energy_is_bounded(self):
        mats=np.zeros((3,18))
        mats[:,6],mats[:,10]=1,-1
        mats[0,5:7],mats[0,17]=[1,1.49],.10
        mats[1:,5]=2
        mats[1,11:14]=1
        mats[2,11:14]=1.49**2  # cancels radiance eta^2 on the lower side
        scene=diagnostic_scene(self.scene,[(horizontal_quad(0,1e6,True),0),
                                          (horizontal_quad(2,1e6,False),1),
                                          (horizontal_quad(-2,1e6,True),2)],mats)
        flags=np.array([1,1,1,1,1,1,0,0,1],dtype=np.int64)
        values=np.array([trace_path((0.,1.,0.),(0.,-1.,0.),scene,flags,3,0,1,sample_seed(0,i,2026))[0]
                         for i in range(1024)])
        self.assertTrue(np.isfinite(values).all())
        self.assertGreater(values.mean(),.96)
        self.assertLessEqual(values.max(),1+1e-10)
        rng=np.random.default_rng(38)
        directions=[]
        for u,v in rng.random((256,2)):
            m=visible_ggx_normal((0.,-1.,0.),(0.,1.,0.),.10,u,v)
            _,direction,tir=dielectric((0.,-1.,0.),m,1.,1.49)
            self.assertFalse(tir)
            directions.append(direction)
        self.assertGreater(np.std(np.array(directions)[:,0]),.01)

    def test_logo_bow_moves_geometry_and_keeps_box_seams(self):
        mesh=next(m for m in load_obj(ROOT/'assets/models/cornell_scene.obj') if m.name=='Pie_Cube')
        old,new=_box_faces(mesh),_box_faces(mesh,.018)
        p0,n0,uv=old['front']
        p1,n1,uv1=new['front']
        np.testing.assert_array_equal(uv,uv1)
        delta=np.linalg.norm(p1-p0,axis=2)
        self.assertGreater(delta.max(),.012)
        self.assertLessEqual(delta.max(),.018001)
        seams=(uv[:,:,0]<.01)|(uv[:,:,0]>.99)|(uv[:,:,1]<.01)|(uv[:,:,1]>.99)
        np.testing.assert_array_equal(p0[seams],p1[seams])
        self.assertGreater(np.linalg.norm(n1-n0,axis=2).max(),.03)
        for face in ('back','right','left','top','bottom'):
            np.testing.assert_array_equal(old[face][0],new[face][0])

    def test_raised_and_depressed_meniscus_join_a_closed_contact_ring(self):
        meshes=load_obj(ROOT/'assets/models/cornell_scene.obj')
        cup=build_cup_mesh(next(m for m in meshes if m.material=='Cup').positions.reshape(-1).tolist())
        water=next(m for m in meshes if m.material=='Water').positions.reshape(-1).tolist()
        level=max(water[1::3])
        for profile,rise in (('ellipse',.008),('ellipse',-.006),('circle',.012),('circle',-.012)):
            p,n=build_water_volume(water,cup,contact=True,rise=rise,width=.028,profile=profile)
            points=np.asarray(p).reshape(-1,3,3)
            normals=np.asarray(n).reshape(-1,3)
            self.assertTrue(np.isfinite(normals).all())
            np.testing.assert_allclose(np.linalg.norm(normals,axis=1),1.,atol=1e-12)
            volume=np.einsum('ij,ij->i',points[:,0],np.cross(points[:,1],points[:,2])).sum()/6
            self.assertGreater(volume,0.)
            edges={}
            for tri in np.round(points,7):
                for a,b in ((0,1),(1,2),(2,0)):
                    key=tuple(sorted((tuple(tri[a]),tuple(tri[b]))))
                    edges[key]=edges.get(key,0)+1
            self.assertTrue(all(count==2 for count in edges.values()))
            flat=points.reshape(-1,3)
            r=np.hypot(flat[:,0]-cup.center[0],flat[:,2]-cup.center[1])
            ring=flat[np.abs(r-r.max())<1e-7]
            np.testing.assert_allclose(ring[:,1],level+rise,atol=2e-8)
            if profile=='circle':
                _,surface_n=build_water_surface(water,rise=rise,width=.028,profile=profile)
                # Finite contact angle keeps reflection normals spread across
                # the arc rather than collapsing at a vertical cusp.
                self.assertGreater(np.asarray(surface_n).reshape(-1,3)[:,1].min(),.65)

    def test_lower_foam_albedo_keeps_upper_color_and_geometry(self):
        config=copy.deepcopy(self.config)
        config['materials']['mint'].pop('lower_tint',None)
        base,_,_=load_scene(config=config)
        np.testing.assert_array_equal(base.v0,self.scene.v0)
        np.testing.assert_array_equal(base.e1,self.scene.e1)
        np.testing.assert_array_equal(base.e2,self.scene.e2)
        mid=self.info['materials'].index('mint')
        tid=int(self.scene.materials[mid,10])
        self.assertGreaterEqual(tid,0)
        np.testing.assert_allclose(texture_color(self.scene,tid,.5,1.),[1.,1.,1.])
        np.testing.assert_allclose(texture_color(self.scene,tid,.5,0.),[self.config['materials']['mint']['lower_tint']]*3)
        uv=self.scene.uvs[self.scene.material_ids==mid]
        self.assertEqual(uv[:,:,1].min(),0.)
        self.assertEqual(uv[:,:,1].max(),1.)


if __name__=='__main__':
    unittest.main()
